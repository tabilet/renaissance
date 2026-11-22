# Status M10 - Identify nested gas patches

| Item | State | Evidence |
|---|---|---|
| Distinguish sheet-normal, in-sheet cross-spine and axial feeding | [x] | [Analytic moving-frame control](../../experiments/m10/feeding-control.json) and [blinded directional tests](../../experiments/m10/holdout-results.json). |
| Verify masked detections and associations across fixtures | [x] | 27 held-out scenes and 24 true objects; 24 recovered with 6 correct links and no extra flow detections or links in this fixture family. |
| Count how many true high-contrast structures are added | [x] | Zero relative to either tested spherical screen; the same 24 true high-contrast structures were recovered. The flow benefit was rejecting extra candidates and false nesting. |
| Test dependence on support and hand off physical outcome questions | [x] | [Resolution control](../../experiments/m10/resolution-control.json), separate M09 density null, and [interpretation](../../docs/m10-nested-patches.md). |

The classification is kinematic and synthetic. Whether a particular geometry stays cold, bound and capable of fragmentation is M11. The Stage 4 real-data gate (M16) remains in place.
