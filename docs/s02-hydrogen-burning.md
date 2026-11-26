# S02: sustained central hydrogen burning on the quarter-rate tracks

Scope: S06's three cold-boundary MESA r26.04.1 tracks at 1.1025 × 10⁻³ M☉/yr (`q0`, `q_mesh`, `q_dt`) and three control runs. The rule was [frozen](../experiments/s02/plan.json) before it was applied to any track or any control was run. It is not blind: S06's onset marks were known. **The onset found here, 42.5 M☉, lies outside S06's scored windows.** S06 validated this track only for 60–100 M☉, and its 20–40 M☉ window missed at 20 M☉. Peter ruled on 2026-11-24 that the quarter-rate track is enough to open S02 on that condition. Numbers: [results.json](../experiments/s02/results.json) and [control-results.json](../experiments/s02/control-results.json). Method and reproduction: [experiments/s02/README.md](../experiments/s02/README.md).

This is a classifier and its evidence for one engine setup, not a claim about real first stars. It is not a C1 result in S07's sense: S07 was not rescored.

## The rule

On every saved row the classifier computes three quantities:

- **share:** MESA's hydrogen-burning power over the star's internal luminosity, L_H / L_intrinsic. Escaping accretion power, GM Ṁ / R, is not part of L_intrinsic.
- **gamma:** hydrogen-burning power per unit mass in the central 0.1 M☉, from MESA's own H-1 destruction rate there, divided by the star's average L_H / M.
- **fuel:** the fraction of the H-1 in the central 0.1 M☉ used since the first row.

A row qualifies when share ≥ 0.8 and gamma ≥ 1. An episode is a run of qualifying rows. It is **sustained** once it has lasted one thermal time, ∫ dt / t_KH with t_KH = GM² / (RL), and fuel ≥ 10⁻³. It is **transient** if it ends sooner. It is **deadline-limited** if the track ends first. A track without the central budget columns is **model-limited** and gives a proxy only. A sustained episode is qualified model-limited if S06's energy or cumulative hydrogen checks fail before confirmation. It is qualified sampling-limited if it has fewer than 20 rows or any step longer than 5% of the window.

The share threshold is Hosokawa & Omukai's (2009b) and the fuel threshold Sharda et al.'s (2025). Gamma and the window are this plan's own, set on stated grounds. Nine pairs of share threshold (0.5, 0.8, 0.9) and window length (0.5, 1, 2 thermal times) are reported beside the baseline.

## Controls

Each control has a known answer, "not sustained". All three were run once, and each reached its designed phase.

| Control | What it is | Verdict, all nine pairs |
|---|---|---|
| Hot contracting | S06's 16 M☉ model with accretion off, to 10⁻⁴ of central H-1 used | none; hydrogen power at most 5% of L |
| Accretion-luminous | 1 M☉ seed at 10⁻² M☉/yr to 10 M☉ | none; GM Ṁ / R up to 950 L_intrinsic |
| Deuterium | 1 M☉ seed with D = 3 × 10⁻⁵, no accretion, to 5 Myr | transient at share 0.5 and 0.8, none at 0.9 |

Deuterium burning gives a share of 0.83, central and with gamma ≥ 1. A share-only rule would have called it. It lasted 0.09 of a thermal time and used 2 × 10⁻⁵ of the central hydrogen, so both the window and the fuel threshold reject it. No published mark fires on any control. The controls do not test a shell-only episode; that case is covered only by the unit tests on invented tracks.

## Result

**Sustained central hydrogen burning begins at 42.5 M☉ on all three tracks** (42.49–42.51). The tracks differ by 0.04%, less than one saved row (about 0.028 M☉, 0.07%, near onset). So the onset is resolved to one row, and its numerical spread is at most that. It is confirmed at 89.1–89.2 M☉, after one thermal time. Before onset, `q_dt` has one transient of 3 rows at 42.47 M☉. No track is model-limited or sampling-limited.

- **Sensitivity.** The onset moves from 42.0 to 42.7 M☉ as the share threshold goes from 0.5 to 0.9. The window does not move the onset; it moves the confirmation, to 61–62 M☉ at half a thermal time. With two thermal times every track is deadline-limited: at 100 M☉ only 1.2 thermal times have passed since onset. At this rate t_KH (26,000 yr at onset, 49,000 at confirmation) is comparable to the time left to 100 M☉. So the question "is it sustained?" can only just be answered before the deadline.
- **At onset** (`q0`): L_intrinsic is 5.6 × 10⁵ L☉: nuclear 4.6 × 10⁵, gravothermal 7.3 × 10⁴, accretion term 3.2 × 10⁴. The gravothermal term is the remainder (FND-03), so the sum closes by construction. CNO power exceeds pp by a factor of 5. It runs on a central C-12 abundance of 8 × 10⁻¹², all made by 3-alpha: the accreted gas has Z = 0. log T_c is 8.11 and the convective core is 6.8 M☉.
- **Published marks** (`q0`): CNO over pp 41.33, share 0.8 and stays 42.49, L_nuc = L 42.90, fuel relative 10⁻³ 42.91, fuel absolute 10⁻³ 44.04, t_KH = t_acc 7.94, radius turn (joining proxy) 59.01 M☉. The classifier's baseline onset is the first saved row after Hosokawa & Omukai's interpolated mark (42.49). Gamma is about 16 there, far above 1, so the central condition does not delay it.

## Definitional uncertainty for S03

By the plan's definition, over every published mark and the nine onsets, the spread is 7.9–59.0 M☉, 120% of the onset. That number is dominated by two marks of other epochs. t_KH = t_acc marks the start of contraction, and the radius turn marks its end. Without them the onset-type marks and onsets span 41.3–44.0 M☉, **6.4%** of the onset. That reading was added after the plan and is not frozen. S03 must say which spread it compares against before its first run. The 6.4% is below the 20% first term of S06's `U`. With either reading, a C4 difference is only notable if it exceeds 20%.

## Limits

- One code, one boundary (cold), one rate. The thresholds are published or stated, not derived.
- The central region is the inner 0.1 M☉, as S06 exported it.
- Joining is a radius proxy, not a comparison with a ZAMS model.
- A different thermal time would move the confirmation; the onset would not move.
- Not claimed: a burning-onset mass for real stars, or anything at other rates or boundaries.
