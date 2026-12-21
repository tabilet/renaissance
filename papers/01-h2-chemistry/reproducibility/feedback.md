# Reproducing the thermal feedback comparison

[Analysis](../thermal-feedback.md) · [Primary evidence guide](README.md)

Use the same versions and source tree as the primary experiment. Its published results stay in `primary/` adjacent to the scripts. Use an unused output path. From the repository root run

```sh
export PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
p=papers/01-h2-chemistry/reproducibility
python3 -B "$p/feedback.py" predict "$p/primary" feedback
python3 -B "$p/feedback.py" evaluate "$p/primary" feedback
python3 -B "$p/feedback_kernel.py" "$p/primary" feedback/kernel.json
```

The [solver](feedback.py) uses the primary code’s segmented Radau solver with the original two settings. Only the six reference histories are regenerated at each resolution. The three updates of the predicted paths cover the existing nine initial states per history. Coefficients come from the reference in the first pass and from the immediately preceding prediction thereafter. The decision to try one and two updates was made before the development calculation. There is no outcome-based stopping or calibration. The original outcomes were already known.

**Checks and provenance**

- [Prediction seal](feedback/seal.json) records the solver hash, input versions and twelve file digests. Prediction uses no coupled target files. Evaluation verifies those checksums, the primary inputs and the archived forecast and target indexes before recomputing the original scores. [Output checksums](feedback/SHA256SUMS) also cover the analysis files.
- The coefficient interpolants split at ramp end and every 300 K crossing of the preceding path. The solver uses four or eight subdivisions per preceding step, with separate cubic splines on smooth segments. It evaluates the partial slope by complex step at fixed collider density. The heat balance integrates unsplined coefficients with five-point Gauss quadrature on the union mesh. The same check integrates the reciprocal electron fraction and molecular formation.
- Each [prediction block](feedback/n120-r0.8-v1.json) uses the primary event schema. The three balance errors are scaled weighted heat, reciprocal electron fraction and formation residuals. The diagnostic thermal terms integrate weighted Compton loss, molecular loss at the expansion point and its correction, all in K. These residuals check the approximation’s numerical solution, separate from the errors against the coupled model.
- [Comparison](feedback/comparison.json) uses the original binary interval scoring function and retains both resolution envelopes. The score names correspond to fixed reference power, thermal response alone, then one and two coefficient refreshes. Only first entry with uniform exits is scored here. The script stops on a domain exit or resolution inconsistency in a corrected prediction. No such stop occurred. Blank entries in [cells](feedback/cells.csv) belong to the earlier frozen prediction. Times are Myr from compression onset. For individual errors omit the reference at multipliers (1,1).
- The [local kernel check](feedback_kernel.py) integrates (17) differentiated at the reference. It uses composite Simpson quadrature on each smooth segment with 1,024 then 2,048 subintervals. [Output](feedback/kernel.json) lists electron then seed slopes in Myr per unit natural log and the dimensionless integral of the damping rate up to entry. Only the original reference states are used. The coupled comparison slopes are read from the primary archive.
