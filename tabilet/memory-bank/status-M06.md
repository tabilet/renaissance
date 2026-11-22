# Status M06 - Specify coupled linear theory and validation checks

| Item | State | Evidence |
|---|---|---|
| Specify gravity, thermal closure, conventions, and solver handoff | `[x]` | [Linear physics](../../docs/m06-linear-physics.md). |
| Validate coupled pressureless limits | `[x]` | Common EdS growing and decaying modes; compensated density and relative-velocity modes. |
| Validate peculiar and proper flow diagnostics | `[x]` | EdS plane: axial turnaround z=3, volumetric turnaround z=5/3 for the fixture's selected shell-crossing epoch. |
| Quantify projection versus full-volume reconstruction | `[x]` | Sightline regression variance 9/32; full-field FFT error below 10⁻¹². |

[Commands and output](../../experiments/m06/README.md). [Reference results](../../experiments/m06/results.json).

M06 completes the theory and exact/synthetic verification gate. M07 is planned and will produce the coupled cosmological transfers. M08 will assess the matched baryon-gravity and thermal controls. The Stage 3 real-data gate remains unresolved.
