# Renaissance Research Stages

**Current stage.** STG-02 is complete through M11. STG-03 cooling (M12) is complete within its reduced-model scope; binding (M13) is complete within its reduced-model scope; the M14 reduced checks are complete, with the physical M13-to-protostar transition unresolved. [stellar milestones](memory-bank/stellar-milestones.md) are a conditional stellar-evolution study. [S01](memory-bank/status-S01.md) reconstructed the reference benchmark; [S05](memory-bank/status-S05.md) tested the solver and reporting controls; the actual accreting run remains open. S06 validates that run before S02 can start. The data gate still blocks the simulation comparison in STG-04.

## STG-01 - Literature review and data feasibility

Develop and test an early gas-patch definition on synthetic fields, review primordial H₂ chemistry, compare pancake and compact inflow, summarize the conventional minihalo route, and specify a real-data pilot. [Stage 1 milestone plan](memory-bank/milestone.md#stg-01-milestones). M01–M05 are complete. M05 qualified a reader fixture only and recorded no-go for the real first-core comparison.

## STG-02 - Linear baseline and nested structures in neutral primordial gas

Evolve coupled baryon and cold dark matter perturbations with the thermal history of predominantly neutral hydrogen and helium, including residual Compton coupling. Calculate the linear gas density contrast versus scale and redshift, and verify the flow diagnostics on fields with known answers. Keep the later photoionized gas regime separate. [Stage 2 milestone plan](memory-bank/milestone.md#stg-02-milestones). M06–M11 are complete. M08 supports retaining baryon perturbation gravity. M09 establishes the matched aperture, proper strain and full-density controls without claiming a cosmological sheet count. M10 completed the blinded synthetic comparison of filaments within sheets and knots within those filaments. The flow detector improved precision, with no additional true high-contrast objects on that holdout. M11 completed the fragmentation limits and matched comparison with spherical Jeans selection. The nested route captured one different qualifying case but did not improve yield in the controlled comparison. The hierarchy describes a candidate pathway; it does not require every first-star progenitor to pass through it.

## STG-03 - Establish the physics from primordial gas to the first stars

Separate four questions: whether primordial H/He gas cools (M12), whether it remains gravitationally bound and contracts (M13), whether a bound core produces a hydrostatic protostar (M14), and whether the protostar reaches sustained hydrogen burning ([stellar milestones](memory-bank/stellar-milestones.md), formerly M15). Require an explicit handoff and a failure or indeterminate state at each step. The sequence is a bookkeeping framework; cooling, compression, and binding can evolve together. This stage needs no qualified cosmological simulation dataset. [Stage 3 milestone plan](memory-bank/milestone.md#stg-03-milestones).

Use zero external stellar UV for the pre-stellar baseline while keeping the CMB and residual ionization. Evaluate each endpoint against cosmic time available since the onset of the relevant patch history and against the gas residence time. M12's imposed times remain controlled experiments.

## STG-04 - Test patch-to-core predictions in qualified simulations

Use M16 (formerly M13) to test early predictors against independent, later gas-core outcomes on the same regions. Compare spherical Jeans, nested flow, and their combination at matched follow-up budgets. Keep the Jeans-missed M11 case as a testable lead; audit dependence on initial power, gas thermal response, and numerical resolution separately. The M05 data gate and [Stage 4 readiness checklist](memory-bank/stage-4-readiness.md) must be cleared before comparison. Simulations are controlled tests of specified models, not ground truth about nature. [Stage 4 milestone plan](memory-bank/milestone.md#stg-04-milestones).

## STG-05 - First sources and reionization recovery

Model escaping ionizing photons, photoheating, gas loss, and the recovery of cold gas and star formation. State the assumptions for converting any validated core outcome to a stellar source. Test whether the patch definition remains useful after heating. Use THESAN-ZOOM for halo-scale comparisons and Lumina for large-scale ionization.

## STG-06 - Observational comparisons and paper

Compare galaxy abundance and Lyα forest statistics near z ≈ 3 as distinct checks on later evolution. Package the methods, provenance, code, and figures for review. A standalone STG-04 result can be written up before the later tests are complete.
