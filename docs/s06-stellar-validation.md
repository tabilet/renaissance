# S06: validating the cold-boundary stellar track

Scope: MESA r26.04.1, cold surface-state accretion from a 1 M☉ seed, no deuterium (except one sensitivity run), at 1.1025 × 10⁻³ M☉/yr (quarter rate) and 4.41 × 10⁻³ M☉/yr (fiducial). The plan was [frozen](../experiments/s06/plan.json) before any run; the [open windows](../experiments/s06/open-windows.json) were committed before the reserved one was opened. Full numbers: [results.json](../experiments/s06/results.json). Method and reproduction: [experiments/s06/README.md](../experiments/s06/README.md).

## Result

**Verdict against the frozen plan: not validated at the fiducial rate; partly validated at the quarter rate.** This is not a claim about real first stars; it is a check of one engine setup against one published calculation (Omukai & Palla 2003, OP03).

| Test | Quarter rate | Fiducial rate |
|---|---|---|
| Runs to 100 M☉ | yes (3 of 3 runs) | yes (3 of 3 runs) |
| Resolution: all marks converge to 1/15 | **pass**, largest shift 0.12% | **fail**: share 0.9 and 1.0 not reached by 100 M☉ in any run |
| `U` second term | 0.36% of the mark mass | not filled (see below) |
| Energy error ≤ 10⁻³ per step | pass in all three runs | **fail** in `f0` (3.2 × 10⁻³) and `f_mesh` (1.6 × 10⁻³); pass in `f_dt` (7.6 × 10⁻⁴) |
| Central H-1 closure to 10⁻³ | pass in `q0`, `q_dt`; `q_mesh` see below | pass in `f0`, `f_dt`; **fail** in `f_mesh` |
| Onset shift from seed entropy and from deuterium ≤ 20% | **pass**, largest 3.4% | not run |
| OP03 early 1–5 M☉ | miss | miss |
| OP03 swelling 8–15 M☉ | miss | miss |
| OP03 contraction 20–40 M☉ | miss | miss |
| OP03 late 60–100 M☉ | pass (largest 0.017 dex; not blind) | **reserved window: miss**, radius at 100 M☉ only (−0.291 dex) |

Largest shifts where a mark exists at both rates: quarter 0.12%, fiducial 0.23%. The fiducial shift is informative, not a pass; the plan fails a pair if any mark is missing.

## What the tests say

- **Quarter rate.** Mesh and timestep shifts are small (0.01–0.12%), so `U`'s second term is far below the 20% first term. The late window matches OP03 to 0.017 dex. The contraction window misses only at 20 M☉ (radius −0.108 dex); the 30 and 40 M☉ anchors are within 0.05 dex. The S05 result is not blind for this rate.
- **Fiducial rate.** The track crosses CNO over pp at 77.2 M☉ and share 0.5 at 80.8 M☉, but L_nuc/L_intr stays below 0.9 to 100 M☉. In the late window 60 and 80 M☉ match OP03 (R +0.092 and +0.037 dex, L within 0.044). At 100 M☉ the MESA radius is 0.291 dex below OP03's 111 R☉, which is the only miss in that window; L matches to 0.012 dex. So the two calculations separate between 80 and 100 M☉. The plan calls the late window the reserved phase of the same family (OP03), so it validates nothing independent of it.
- **Energy.** The failing fiducial steps are at 10.78 M☉, at the swelling peak, with time steps down to about 10⁻⁵ yr. The measure divides by L dt, so a very short step makes it large. The summed energy error over each whole run is at most 7 × 10⁻⁹ of the change in the star's total energy, so the per-step failure looks like a property of the measure; that reading is not a frozen test, the limit was not changed, and the check still fails.
- **Central H-1.** `f_mesh` fails by the cumulative rule. `q_mesh` passes cumulatively at 9.99 × 10⁻⁴ (limit 10⁻³) but one interval fails at 1.2 × 10⁻³ of its nuclear term (−2.6 × 10⁻⁵ M☉ at 40 M☉). The plan's wording did not say which reading applies. The report uses the stricter one, so `q_mesh` is not counted as a pass. Interval by interval, transport minus MESA's mixing term is 1.2 × 10⁻³ of the nuclear term in `q_mesh`'s one failing interval and 3.6–4.9 × 10⁻³ in `f_mesh`'s three (37, 40 and 74 M☉). The other four runs have none. Remeshing is a possible cause, untested.

## Seed entropy and deuterium

The specification asks for "a check of the boundary/entropy assumptions", and S05 deferred a deuterium run to S06. The first frozen plan had neither. Two quarter-rate runs were added under a [second frozen plan](../experiments/s06/plan-sensitivity.json), each changing one thing from `q0`. `q_entropy` uses a lower-entropy seed: 25.8 R☉ against 84.4 R☉, close to OP03's 26.7 R☉ at 1 M☉. `q_deut` adds D and He-3 at 3 × 10⁻⁵ in the seed and in the accreted gas. The rule fixed before either run: S06 closes only if both reach 100 M☉ and all five onset marks, and no mark moves by more than 20%. Numbers: [sensitivity-results.json](../experiments/s06/sensitivity-results.json).

**Result: pass.** The lower-entropy seed moves every mark 2.0–2.5% earlier (CNO over pp at 40.5 M☉, fuel 10⁻³ at 41.8 M☉). Deuterium moves every mark 3.0–3.4% later (42.6 and 44.4 M☉). The shifts are 17–29 times the largest numerical shift (0.12%) and well inside the 20% first term of `U`.

What it says, and does not:

- At this rate and with this boundary, onset hardly depends on the seed's entropy or on deuterium. The plan's limits apply. It is one change of each, made alone, at one rate. The cold boundary itself is not varied. A small shift does not show that either choice is right.
- As information only (not blind, nothing rescored): with deuterium, all six 20–40 M☉ contraction anchors lie within 0.1 dex of OP03 (largest −0.055 dex). Without it, `q0` missed at 20 M☉ (−0.108 dex). The lower-entropy seed does not help there (−0.149 dex). Both runs still miss the early and swelling windows. This suggests that deuterium accounts for the 20 M☉ miss, and that neither change accounts for the earlier ones. Neither run tests the seed mass or the cold boundary.
- Energy: `q_entropy` fails the per-step check (1.4 × 10⁻³), entirely from four steps at 7.46 M☉ in the swelling. Its summed error is 9 × 10⁻¹¹ of the total energy change. This is the same pattern as `f0`. `q_deut` passes. Central H-1 passes cumulatively in both. `q_deut` has one interval over 10⁻³ (1.95 × 10⁻³ at 22.0 M☉).
- Cost: with deuterium the run took 28,336 models and 26 h, against 5,554 models and 1.4 h for `q0`. This matters for the run budgets of later milestones.

## Declared domain

What this plan supports: the cold-boundary track at the quarter rate, for mass 60–100 M☉, and nothing earlier. The quarter-rate onset marks (41.3–42.9 M☉) lie between the 40 M☉ anchor, which matches to 0.013 dex, and the 60 M☉ anchor, in no scored window; the contraction window that ends at 40 M☉ failed at 20 M☉. So onset at this rate is **close to, but not inside, a passing window**. At the fiducial rate nothing is inside a passing window.

Departures from OP03 that are part of every scored miss: 1 M☉ seed, cold boundary, no deuterium. The sensitivity runs show that the seed entropy and deuterium move onset by at most 3.4% at the quarter rate. They also suggest that deuterium explains the 20 M☉ miss. The early and swelling misses are left to the seed mass and the cold boundary, untested. The declared domain is not widened: no window is rescored.

## Consequences

- **S02 gate.** The S06 specification says S02 begins only after a validated model "independently supplies structure and central-fuel evidence". By the frozen rules that is not met at the fiducial rate, and only partly at the quarter rate. Peter ruled on 2026-11-24 that it is enough to open S02, at the quarter rate only, with onset labelled as outside the scored windows. The ruling was given before the seed-entropy gap was reported; the sensitivity runs then passed their frozen rule, so the ruling stands as given.
- **`U`.** The plan uses the larger rate's fraction for both rates. The fiducial term does not exist under the rule, so `U`'s second term is not filled from the fiducial run. The quarter-rate value (0.36%) is reported; `U` would be 20%, the first term, in either case, because the fiducial 0.23% × 3 is also below 20%, but the plan's rule is not satisfied and this report does not call it satisfied.
- **Bursty trials.** Trial 1 (8.82 × 10⁻³ bursts) did not converge. Trial 2 (3.675 × 10⁻³ bursts, same mean) passed its frozen checks. Both are [unscored](../experiments/s06/README.md).
- **Deuterium in S02 and S03.** Every scored run omits deuterium. With it, onset is 3.0–3.4% later at the quarter rate, and a run costs about 20 times the wall clock.
- **Not claimed:** a burning-onset result, a match to real protostars, or anything about which accretion boundary is right.
