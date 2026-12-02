# Renaissance Research Stages

**Current stage.** STG-02 is complete through M11. STG-03 cooling (M12) is complete within its reduced-model scope; binding (M13) is complete within its reduced-model scope; the M14 reduced checks are complete, with the physical M13-to-protostar transition unresolved. [stellar milestones](memory-bank/stellar-milestones.md) are a conditional stellar-evolution study. [S01](memory-bank/status-S01.md) reconstructed the reference benchmark; [S05](docs/history/status-S05.md) ran and replayed a declared accreting pilot (1 to 100 M☉, quarter rate, cold boundary) and is closed. [S07](docs/history/status-S07.md) decided, from published work alone, that the lane can add one result: go, narrowly, on bursty versus smooth accretion at matched delivered mass ([claims table](../docs/literature/s-lane-claims-table.md#part-4-scores-and-decision-2026-11-24)). It ran no solver and shows no such effect; a null is likely. [S06](docs/history/status-S06.md) validated the cold-boundary track partly, at the quarter rate only, and is closed; seed entropy and deuterium move onset by at most 3.4%. Peter ruled its quarter-rate track enough to open [S02](docs/history/status-S02.md), which is closed: sustained central hydrogen burning at 42.5 M☉ on those tracks, outside S06's scored windows. [S03](docs/history/status-S03.md) is closed: bursty versus smooth accretion at matched delivered mass is a null at the quarter rate on the cold boundary (onset +1.31 M☉, 3.1%, inside the 20% uncertainty). [S04](docs/history/status-S04.md) audited the chain from gas patch to star ([claims table](../docs/s04-patch-to-star-audit.md)): the stellar tracks are conditional on a literature seed and an imposed rate, and the envelope-to-seed bridge and the cosmic clock remain unresolved. [M17](docs/history/status-M17.md) is closed: one spherical radiation-hydrodynamics calculation from the M13 envelope reaches a hydrostatic seed of about 0.06 M☉, then feeds a 10 AU sink at 0.2–2.7 M☉/yr. B1 (inflow and mass budget) passes; B2 fails because the whole seed is model-limited (helium ionization is omitted), and B3 fails because the seed radius and the sink rate are not converged. The literature seed stays the only usable one, and the stellar tracks stay conditional on it and an imposed rate ([M17 report](../docs/m17-envelope-to-seed.md)). [M18](docs/history/status-M18.md) is closed: its documentation survey found no qualifying dataset; six public Renaissance runs and THESAN-ZOOM (not yet released) have no requirement ruled out, but none can pass without real files read, so S4-07 stays open ([M18 report](../docs/m18-data-survey.md)). The data gate still blocks the simulation comparison in STG-04. [M19](docs/history/status-M19.md) is closed: with helium ionization added, M17's baseline cloud reaches a hydrostatic seed of about 0.06 M☉ that is not model-limited and converges between N = 1,024 and 2,048 (mass 4.1%, radius 7.4%), with no halo and with the no-gravity control. With the pilot halo's gravity acting, the N = 2,048 seed (0.037 M☉) is model-limited and N = 1,024 reached no support by the wall limit, so that setting is not yet fit for M20 ([M19 report](../docs/m19-bridge-physics.md)). M20 is next.

## STG-01 - Literature review and data feasibility

Develop and test an early gas-patch definition on synthetic fields, review primordial H₂ chemistry, compare pancake and compact inflow, summarize the conventional minihalo route, and specify a real-data pilot. [Stage 1 milestone plan](memory-bank/milestone.md#stg-01-milestones). M01–M05 are complete. M05 qualified a reader fixture only and recorded no-go for the real first-core comparison.

## STG-02 - Linear baseline and nested structures in neutral primordial gas

Evolve coupled baryon and cold dark matter perturbations with the thermal history of predominantly neutral hydrogen and helium, including residual Compton coupling. Calculate the linear gas density contrast versus scale and redshift, and verify the flow diagnostics on fields with known answers. Keep the later photoionized gas regime separate. [Stage 2 milestone plan](memory-bank/milestone.md#stg-02-milestones). M06–M11 are complete. M08 supports retaining baryon perturbation gravity. M09 establishes the matched aperture, proper strain and full-density controls without claiming a cosmological sheet count. M10 completed the blinded synthetic comparison of filaments within sheets and knots within those filaments. The flow detector improved precision, with no additional true high-contrast objects on that holdout. M11 completed the fragmentation limits and matched comparison with spherical Jeans selection. The nested route captured one different qualifying case but did not improve yield in the controlled comparison. The hierarchy describes a candidate pathway; it does not require every first-star progenitor to pass through it.

## STG-03 - Establish the physics from primordial gas to the first stars

Separate four questions: whether primordial H/He gas cools (M12), whether it remains gravitationally bound and contracts (M13), whether a bound core produces a hydrostatic protostar (M14), and whether the protostar reaches sustained hydrogen burning ([stellar milestones](memory-bank/stellar-milestones.md), formerly M15). Require an explicit handoff and a failure or indeterminate state at each step. The sequence is a bookkeeping framework; cooling, compression, and binding can evolve together. This stage needs no qualified cosmological simulation dataset. [Stage 3 milestone plan](memory-bank/milestone.md#stg-03-milestones).

Use zero external stellar UV for the pre-stellar baseline while keeping the CMB and residual ionization. Evaluate each endpoint against cosmic time available since the onset of the relevant patch history and against the gas residence time. M12's imposed times remain controlled experiments.

## STG-07 - Gas-to-star study across cosmological and inflow models

Placed after STG-03, whose physics it builds on. It needs no simulation data, so the M05 gate does not block it; its ID is the next unused one, not its position.

**Intent.** Peter, 2026-11-27: a standalone research paper on gas-to-star formation that holds whether or not a given cosmological or inflow model holds. The inflow-patch work, and any other supply model, can cite it and adopt its result.

**Claim, stated conditionally.** Take a metal-free cloud with a given mass, radius, temperature, composition, infall speed and spin. Its gas is always self-gravitating, and the host is an option:
- no dark-matter halo;
- a dark-matter halo of stated mass and profile whose gravity acts on the gas, as a static potential;
- the same halo present but contributing no gravity to the gas, as a control that isolates the halo's effect.

For each case the study asks what seed forms, what inflow rate onto it follows over time, and whether sustained hydrogen burning starts before the supply ends.

**Builds on.** M12 cooling and M13 binding, restated as general criteria; M17's code and result; the S02 burning criterion, the S03 null and the S06 track.

[Stage 7 milestone plan](memory-bank/milestone.md#stg-07-milestones), approved by Peter 2026-11-27: M19 (bridge physics with the host option), M20 (cloud and host sweep), [S08](memory-bank/stellar-milestones.md#s08---hydrogen-burning-onset-on-computed-inflow-histories) (burning onset on the computed inflow), M21 (supply clock and paper draft). They run after M17 and M18, in that order. Limits stated in the paper: 1D, spherical, no feedback, and any halo a fixed potential that does not respond to the gas. Submission, preprints and any contact with journals or co-authors are Peter's decisions.

## STG-04 - Test patch-to-core predictions in qualified simulations

Use M16 (formerly M13) to test early predictors against independent, later gas-core outcomes on the same regions. Compare spherical Jeans, nested flow, and their combination at matched follow-up budgets. Keep the Jeans-missed M11 case as a testable lead; audit dependence on initial power, gas thermal response, and numerical resolution separately. The M05 data gate and [Stage 4 readiness checklist](memory-bank/stage-4-readiness.md) must be cleared before comparison. [M18](docs/history/status-M18.md) surveyed public datasets against that gate from documentation only and is closed: no route qualifies; it ranks six Renaissance runs and THESAN-ZOOM first and proposes a bounded Renaissance read for Peter's decision ([M18 report](../docs/m18-data-survey.md)). Simulations are controlled tests of specified models, not ground truth about nature. [Stage 4 milestone plan](memory-bank/milestone.md#stg-04-milestones).

## STG-05 - First sources and reionization recovery

Model escaping ionizing photons, photoheating, gas loss, and the recovery of cold gas and star formation. State the assumptions for converting any validated core outcome to a stellar source. Test whether the patch definition remains useful after heating. Use THESAN-ZOOM for halo-scale comparisons and Lumina for large-scale ionization.

Tentative directions, not yet planned as milestones:

- **Emitted ionizing output.** Derive the hydrogen, neutral-helium and singly-ionized-helium ionizing photon rates over time, Q(H), Q(He I) and Q(He II), from validated S-lane tracks; this is the S04 handoff. Include the delay while a bloated, cool accreting protostar emits little ionizing radiation. State whether a blackbody or a model atmosphere is used, and keep emitted photons separate from escaping ones.
- **Escape in sheet and filament geometry.** Follow ionization fronts through the project's analytic sheet, filament and knot density profiles, with a spherical-minihalo control. Measure the breakout direction, escape fraction and heated volume, and when the front reaches the surrounding neutral H/He.
- **Heated Jeans and filtering scales.** Photoheating to about 10⁴ K, and higher once helium is doubly ionized, lifts the Jeans scale from minihalo to dwarf-galaxy mass. Compute the instantaneous Jeans mass and length and the time-lagged filtering mass in linear theory from the M06–M07 baseline. Use gravity from all matter and from baryons alone, and report which patch and halo masses lose gas or cannot capture it.
- **Negative and positive feedback.** Test whether heated gas suppresses nearby core formation. Separately, test whether a recombining fossil H II region, with its extra free electrons, boosts H₂ and HD cooling (extending M12) enough to form later cold cores.
- **Recovery.** Measure how long heated or photoevaporated gas takes to cool and become bound again after the source switches off, on the STG-03 cosmic clock.

Limits: this project does not produce cosmological radiative-transfer simulations. Global reionization histories come only from qualified external products under an M05-style data gate, and any data request needs Peter's approval. A first-star source acts locally; it is not assumed to reionize the universe.

## STG-06 - Observational comparisons and paper

Compare galaxy abundance and Lyα forest statistics near z ≈ 3 as distinct checks on later evolution. Package the methods, provenance, code, and figures for review. A standalone STG-04 result can be written up before the later tests are complete.

Tentative directions, not yet planned as milestones:

- **Galaxy abundance near z ≈ 3.** Compare STG-05's filtering-mass suppression with the observed faint end of the galaxy population. The heated Jeans scale limits gas in dwarf-galaxy haloes; it does not set the size of typical galaxies, which grow by hierarchical collapse.
- **Lyα forest thermal state.** Compare the predicted temperature–density relation of intergalactic gas with measurements near z ≈ 3. There, helium's second ionization, driven mainly by quasars, heats the gas, so any first-star contribution must be separated from that heating.
- **Pressure smoothing.** The filtering length also sets the forest's gas pressure-smoothing scale, which is measured from closely separated quasar sight lines. This gives a direct observational test of the heated Jeans length.
- **Papers.** Possible standalone papers include the STG-04 comparison, STG-07's gas-to-star study, and an S-lane study of burning-onset criteria and the self-made carbon threshold ([gap audit](../docs/literature/s-lane-gap-audit.md)). Observational comparisons use published, qualified measurements; no data request or outreach happens without Peter's approval.
