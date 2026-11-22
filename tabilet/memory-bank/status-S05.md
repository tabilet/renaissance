# Status S05 - Run an accreting metal-free stellar model

**Disposition:** Partial; open. The solver and output infrastructure were tested. No S05-quality growing-star model was run. S06 remains blocked, and S02–S04 remain unstarted.

| Item | State | Evidence |
|---|---|---|
| Check viable stellar code and test a real calculation | [x] | Pinned public GENEC source built and completed solar and zero-metallicity fixed-mass controls. Explicitly not used as a proxy for an accreting protostar. |
| Check MESA path to a growing calculation | [x] | SDK compiler ran; official native host prerequisites remain unmet in the checked workspace. Documented MESA pilot and exact benchmark distinctions. |
| Define and exercise output/provenance checks | [x] | Separate luminosity terms, fixed-central-mass fuel accounting, native artifact hashes; synthetic fixture tests separately labeled. |
| Deliver and independently replay a qualifying accreting run | Open | A suitable MESA or equivalent host and real model run with the required diagnostics are still needed. |

[Bring-up report and next steps](../../docs/s05-stellar-engine.md).
