# S03: bursty versus smooth accretion at the quarter rate (null note)

Scope: one bursty and one smooth MESA r26.04.1 history at a mean of 1.1025 × 10⁻³ M☉/yr, from the same 1 M☉ seed, with the cold boundary of S06. The rule was [frozen](../experiments/s03/plan.json) before the S02 classifier was applied to the bursty track and before the two new runs. It is **not blind**: the bursty track is S06's unscored second trial, and two of its S06 marks were known. Numbers: [results.json](../experiments/s03/results.json). Method and record: [experiments/s03/README.md](../experiments/s03/README.md).

**The result holds for cold accretion only.** The onset lies outside S06's scored windows: S06 validated this track for 60–100 M☉ and missed its 20–40 M☉ window at 20 M☉.

## The pair

- **Smooth:** S06's `q0`, constant 1.1025 × 10⁻³ M☉/yr.
- **Bursty:** S06's `trial2`, 3.675 × 10⁻³ M☉/yr for 250 yr then 2.45 × 10⁻⁴ for 750 yr, every 1,000 yr, burst first.
- **Matching:** the two deliver equal mass at every period end, about 37 times before onset. Each of the six runs matches its planned history within 2 × 10⁻¹¹ M☉ on every saved row.
- **Bloating:** no burst exceeds the rates S07 cites for bloating of cold-accreting stars (about 4 × 10⁻³ M☉/yr and above). The burst is 0.92 of 4 × 10⁻³.
- **Numerical variants:** the bursty mesh and timestep variants (`b_mesh`, `b_dt`) are new. They change `trial2` exactly as S06's `q_mesh` and `q_dt` change `q0`.

The onset is S02's classifier, unchanged: share ≥ 0.8 and central burning held for one thermal time with 10⁻³ of central hydrogen used.

## Result: null

| | Onset (M☉) | Onset age (yr) |
|---|---|---|
| Smooth `q0` | 42.51 | 37,650 |
| Bursty `trial2` | 43.81 | 38,253 |
| Difference | **+1.31 (3.1%)** | +603 |
| `U` = max(20% of onset, 3 × numerical shift) | 8.50 (20%) | |
| `D`, S02's onset-type definitional spread | 2.71 (6.4%) | |

The difference is below both `U` and `D`. By the frozen rule that is a null.

The numerical shift is 0.018 M☉ (largest of `q_mesh`, `q_dt` and `b_mesh`). `b_dt` is disqualified: its per-step energy error exceeds S06's 10⁻³ from 83.5 M☉, after onset but before confirmation. The result is therefore qualified: the bursty timestep shift is not measured. As the specification requires, no onset is reported for `b_dt`.

## What the difference is

The executor read this after the verdict; it does not change the verdict.

- **Where it comes from:** on the bursty track the share first reaches 0.8 at 37,643 yr, 6 yr before the smooth onset age. The next burst pulls it back to 0.79 within 28 yr. The classifier, frozen with no tolerance, ends that episode as a transient. Sustained burning is counted from the end of the burst.
- **What it reflects:** the 1.31 M☉ is one burst's delay and mostly that burst's mass. It reflects how a burst depresses the burning share, not a change in when the centre starts burning. L_nuc = L is reached at 42.89 against 42.90 M☉.
- **At a stricter threshold:** at share 0.9 the bursts depress the share for four more periods. The bursty onset then moves to 48.2 against 42.7 M☉ (13%). That is above `D` but below `U`, and it is a sensitivity pair, not the frozen baseline.
- **Fuel marks:** they differ by 0.9 M☉ (2.1%).
- **At equal times:** from 10,000 yr on, the bursty star at a period end is 1–5% smaller and 6–31% less luminous inside than the smooth star of the same mass. Its central temperature is within 0.03 dex.

## Literature check

This is a range check, not a calibration. At 10⁻³ M☉/yr, Hirano et al. (2014) put the start of burning at ≃40 M☉, on a track taken from Hosokawa, Omukai & Yorke (2012). Both onsets here are near that. Sakurai et al. (2015, 2016) compared bursty and smoothed histories at mean rates near 0.1 M☉/yr and gave no onset mass. As far as the [claims table](literature/s-lane-claims-table.md) found, this onset difference at matched delivered mass has not been published. It is a null at this rate, amplitude and spacing.

## Limits

- Cold accretion only; one mean rate, one burst amplitude and spacing, one seed, one code.
- Supply is prescribed and never ends before 100 M☉; no feedback is computed.
- Not run: declining supply, steady-rate contrasts, retained accretion heat, seed sensitivity.
- Not blind: S06's marks on the bursty track were known before the freeze.
- No universal onset mass, rate or final stellar mass follows from this pair.
