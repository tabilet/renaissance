# S06: validating the cold-boundary stellar track

Scope: MESA r26.04.1, cold surface-state accretion from a 1 M☉ seed, no deuterium, at 1.1025 × 10⁻³ M☉/yr (quarter rate) and 4.41 × 10⁻³ M☉/yr (fiducial). The plan was [frozen](../experiments/s06/plan.json) before any run; the [open windows](../experiments/s06/open-windows.json) were committed before the reserved one was opened. Full numbers: [results.json](../experiments/s06/results.json). Method and reproduction: [experiments/s06/README.md](../experiments/s06/README.md).

## Result

**Verdict against the frozen plan: not validated at the fiducial rate; partly validated at the quarter rate.** This is not a claim about real first stars; it is a check of one engine setup against one published calculation (Omukai & Palla 2003, OP03).

| Test | Quarter rate | Fiducial rate |
|---|---|---|
| Runs to 100 M☉ | yes (3 of 3 runs) | yes (3 of 3 runs) |
| Resolution: all marks converge to 1/15 | **pass**, largest shift 0.12% | **fail**: share 0.9 and 1.0 not reached by 100 M☉ in any run |
| `U` second term | 0.36% of the mark mass | not filled (see below) |
| Energy error ≤ 10⁻³ per step | pass in all three runs | **fail** in `f0` (3.2 × 10⁻³) and `f_mesh` (1.6 × 10⁻³); pass in `f_dt` (7.6 × 10⁻⁴) |
| Central H-1 closure to 10⁻³ | pass in `q0`, `q_dt`; `q_mesh` see below | pass in `f0`, `f_dt`; **fail** in `f_mesh` |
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

## Not done

The specification also asks for "a check of the boundary/entropy assumptions". Only part of it exists: the OP03 comparison shows what the cold boundary misses. **Seed entropy was not varied**: every run starts from one 1 M☉ seed. S05 also deferred a deuterium-on companion run to S06; the frozen plan left it out. No run here separates seed, boundary and deuterium as causes of the early misses. The quarter-rate track's agreement with OP03 above 30 M☉, from a different seed and boundary, is consistent with those choices being forgotten by then, but it is one comparison and not a test of entropy.

## Declared domain

What this plan supports: the cold-boundary track at the quarter rate, for mass 60–100 M☉, and nothing earlier. The quarter-rate onset marks (41.3–42.9 M☉) lie between the 40 M☉ anchor, which matches to 0.013 dex, and the 60 M☉ anchor, in no scored window; the contraction window that ends at 40 M☉ failed at 20 M☉. So onset at this rate is **close to, but not inside, a passing window**. At the fiducial rate nothing is inside a passing window.

Departures from OP03 that are part of every miss: 1 M☉ seed, cold boundary, no deuterium. This report does not say which one causes each miss.

## Consequences

- **S02 gate.** The S06 specification says S02 begins only after a validated model "independently supplies structure and central-fuel evidence". By the frozen rules that is not met at the fiducial rate, and only partly at the quarter rate. Peter ruled on 2026-11-24 that it is enough to open S02, at the quarter rate only, with onset labelled as outside the scored windows. The ruling was given before the gap under "Not done" was reported.
- **`U`.** The plan uses the larger rate's fraction for both rates. The fiducial term does not exist under the rule, so `U`'s second term is not filled from the fiducial run. The quarter-rate value (0.36%) is reported; `U` would be 20%, the first term, in either case, because the fiducial 0.23% × 3 is also below 20%, but the plan's rule is not satisfied and this report does not call it satisfied.
- **Bursty trials.** Trial 1 (8.82 × 10⁻³ bursts) did not converge. Trial 2 (3.675 × 10⁻³ bursts, same mean) passed its frozen checks. Both are [unscored](../experiments/s06/README.md).
- **Not claimed:** a burning-onset result, a match to real protostars, or anything about which accretion boundary is right.
