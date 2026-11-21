# M01 held-out benchmark: PASS

The detector and gate were frozen in local commit `3e17bfe` before the held-out run. See the [protocol](README.md), [locked configuration](protocol.json), and [per-case output](heldout-results.json). The five unit checks passed. The held-out run covered 108 fields (18 per family).

| Held-out family | Detections or successful recoveries | Median mask IoU | Median normal error | Median center error |
|---|---:|---:|---:|---:|
| Primary two-sided sheet | 18/18 recovered | 0.854 | 0.20° | 0.011 cells |
| Asymmetric sheet plus transverse background (stress) | 18/18 recovered | 0.821 | 1.42° | 0.468 cells |
| Localized one-way throughflow | 0/18 detections | | | |
| Noise-only null | 0/18 detections | | | |
| Localized shear | 0/18 detections | | | |
| Compact convergence (separate geometry control) | 0/18 sheet detections | | | |

For the primary family, the worst IoU was 0.822, the maximum normal error was 0.285°, and the maximum center error was 0.030 cells. No primary field had an extra detection. Each sheet family had six successful recoveries at each injected density-peak count (zero, one, three). Density is intentionally unused by the detector. The asymmetric stress case was outside the gate: its worst IoU was 0.794 and its maximum normal and center errors were 4.22° and 0.534 cells. The asymmetric case adds weaker inflow on one side and a transverse background together; it does not isolate either factor.

**Interpretation.** A velocity-only numerical method can recover a prescribed three-dimensional sheet-feeding volume without a density peak on these grids. The gate measures recovery of an assigned mask for a small family of synthetic fields; sub-cell center agreement reflects those smooth fixtures. Zero observed false detections is a sample count, not a zero population rate. There are no hydrodynamical equations, expansion, or independent collapse outcomes in the fixtures. This result does not show that cosmological sheets precede cores or outperform density/halo baselines.

**Next use.** Keep this as a one-axis reference detector. The synthetic examples and results are available for the M03 comparison. That comparison should distinguish one-axis sheet feeding from other convergent patches and test overlapping structures, curved layers and less uniform backgrounds. Time-resolved retention, thermal and binding diagnostics, and tests against baselines remain later work. M02–M05 are planned and were not activated here.
