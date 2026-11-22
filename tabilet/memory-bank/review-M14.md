# M14 deep review

**Scope.** Review the numerical guardrails, physical claims, and the provenance of the M13 envelope. Preserve the distinction between a prescribed thermochemical parcel, an independent dimensionless radial control, and a cosmological protostar.

## Reproduced issues and fixes

1. **Spatial domain exit.** A final integration step could cross the density ceiling and still report completion; the reported maximum could omit that step. A deliberately short soft-run fixture reproduces the failure. The integrator now brackets the guard on the step's position update and keeps the in-domain endpoint. Reported extrema include that accepted state. The cutoff is a numerical boundary, not a verdict about the physical fate of soft gas.
2. **Thermochemical transition.** The old molecular-continuum applicability guard jumped at the composition threshold; an energy-conserving switch to chemical equilibrium could land just outside the fit and crash. A continuous validity margin and explicit model-limit status replace that behavior. In the highly molecular limit, rounding could also produce a molecular fraction infinitesimally above one-half per H nucleus or erase the separately measurable atomic fraction. The stable equilibrium calculation preserves physical fractions and uses the atomic abundance directly in diagnostics.
3. **Envelope provenance.** The previous check only proved the history matched the supplied summary; it neither authenticated the archived settings nor prevented a replay using the current mutable case registry. The documented M13 commit's summary digest is pinned, its history digest is checked, and the matched sensitivity suite now starts from the archived case configuration. The working calculation and archived configuration are tested to differ only by the declared controls.

## Interpretation

- The continuum emissivity conversion from energy per gas mass to energy per H nucleus agrees with the primary rate's units. The spherical fit and neutral network retain their original domain limitations.
- At roughly 10¹⁸ H nuclei/cm³, the nominal trajectory pressure-density slope is about 1.14 while the frozen-composition response is about 1.37. They measure different quantities. Neither is the independently prescribed pressure law in the radial test.
- Onset time and retained mass in the radial model remain sensitivity results. A halved time-step coefficient with the same output schedule preserves the stiff/soft contrast. A joint run with both a smaller step and a different saved-time schedule still passes the stiff branch, but its first qualifying window shifts. Tightening the permitted retained-radius spread from 20% to 12% prevents the nominal stiff case from meeting one full sound crossing (about 0.95 at best); the conclusion is conditional on the declared definition. Do not use a code-unit onset value as a calibrated formation time.
- The physical M13-to-seed calculation remains open. M14 does not start M15 or supply a calibrated protostar.

All eight original thermochemistry arms retained their stop status, reason and stop density, with a maximum reported endpoint temperature change of about 5 × 10⁻¹² K. All nine original radial arms retained their support classification; the three soft arms now terminate on the in-domain side of their numerical cap.

See the [scientific report](../../docs/m14-primordial-protostar.md) and [M14 status](status-M14.md).
