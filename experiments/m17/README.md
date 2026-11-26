# M17: from the bound envelope to a hydrostatic seed

[plan.json](plan.json) was frozen on 2026-11-26, before any M17 code, test or solver run; the commit that adds it is the freeze. It fixes the physics, the starting profiles, the known-answer tests and their tolerances, the six phase 1 and four phase 2 runs, the B1–B3 pass and fail rules, the literature comparison windows (comparison only), the cosmic-clock rule and the run budget. It also maps each acceptance line of the [specification](../../tabilet/memory-bank/milestone.md#m17---bridge-the-bound-envelope-to-a-hydrostatic-seed) and each of S04's B1–B3 criteria to a check.

**Not blind to scales.** The literature seed scale (about 0.005–0.01 M☉) and continuum trapping near central n ~ 10¹⁸ cm⁻³ were known from M14's report; no M17 value had been computed.

Choices made at freeze, with reasons:

- **Mass grid:** shell edges uniform in log enclosed mass from 2 × 10⁻⁵ M☉ × 256/N to 19,000 M☉, so the seed holds roughly 80, 165 and 330 shells at N = 256, 512 and 1,024.
- **Support test:** M14's `support`, thresholds unchanged. Its core boundary was M14's imposed EOS knee, which M17 does not have; here it is the first shell whose inner edge infalls supersonically. `min_core_radius` was in code units and is set to 0.
- **Sink at 10 AU:** a Lagrangian shell crosses a sink in about its mass over the inflow rate, so a 10 AU sink keeps phase 2 to a few thousand steps per run; a seed-sized sink would need about 10⁹.
- **Rotation as a diagnostic:** specific angular momentum is carried with no force, so every run gives the centrifugal radius for v_edge = 0, 1 and 4 km/s without extra runs.
- **CIA Rosseland bracket:** collision-induced absorption is gray; its Rosseland term is scaled by 0.1 and 10 in two phase 1 runs to bound the window effect of the real band.

Code, tests, runs and results follow in rows 2–7 of [status-M17.md](../../tabilet/memory-bank/status-M17.md).
