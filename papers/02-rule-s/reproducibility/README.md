# Rule-S · Evidence guide

[Paper overview](../README.md)

- [M13 reproduction instructions](../../../experiments/m13/README.md) cover the reduced binding model.
- [Rule-S comparison](https://github.com/tabilet/renaissance/blob/47ad2a4ebd67a6b6c07a6d127b088a28540147ac/docs/drafts/rule-s-general.md) and [validation targets](https://github.com/tabilet/renaissance/blob/147ad561060b8b56a6af90856e40c48f8c7de1c4/docs/drafts/cosmological-validation-targets.md) define the proposed forecast test.

For each score identify the event definition, eligible hosts, forecast time,
input revision and held-out set. Report which hosts needed fallback forecasts
and show the comparison with those hosts excluded as well.

When a figure or table is added, link its identifier to the generating command,
code revision, input manifest and output checksum.

## Paper II · Table 1 and the conditional release calculation

[Derivation](../rule-s-cooling.md) · [Output](transfer.csv) · [Input dictionary](../../01-h2-chemistry/reproducibility/residence.md)

Run in this directory with Python 3.10 or later and its standard library.
Use the three Python files at the same revision as the table. The manifest
below pins the generating code and output by SHA-256. From the repository root
the directory is `papers/02-rule-s/reproducibility`.

```sh
python3 -B test_cooling_rule.py
python3 -B transfer_demo.py | cmp - transfer.csv
sha256sum -c transfer.sha256
```

Inputs are the eight refined (`level=1`) JSON records for the upstream and
narrow starts, two redshifts and two speeds, plus `by_speed.csv` for the
independent regression check, from [Paper I at 775420b](https://github.com/tabilet/renaissance/tree/775420bb71eafff745ce441278aae91780fbb56b/papers/01-h2-chemistry/reproducibility/residence/base).
No installs, simulation outputs outside the repository or downloads are required.

- [cooling_rule.py](cooling_rule.py) implements the parcel bookkeeping and
  equation (6) with a constant hazard and a supplied conversion probability.
  The caller supplies rates and weighted thermal integrals. The parcel class
  is an interface example for a closed parcel. It supplies no new rate fits,
  mechanical solver or birth delay model.
- [transfer_demo.py](transfer_demo.py) uses the saved Paper I crossing records
  directly, without reintegrating the chemistry. Each selected trajectory must
  have a resolved crossing with a single cold spell lasting to the end.
  It checks the stored exposure against the crossing density. For a later imposed
  readiness time it converts exposure to elapsed proper time using
  $[t(U)-t_{100}]/[t_{1000}-t_{100}]=(1-e^{-\alpha U/2})/(1-10^{-1/2})$.
  This follows from the imposed compression law and $t_{\rm ff}\propto n^{-1/2}$.
- [test_cooling_rule.py](test_cooling_rule.py) checks the seed and production
  split, thermal cuts, compression and reheating, coverage, probability limits,
  agreement with Paper I at zero binding delay, and the stored table.

The 288 rows reuse histories. They are not independent clouds. Within each
profile and speed, `axis=x` varies the initial electron fraction and `axis=f`
the initial H₂ abundance, comparing grid index 2 to 0 at every fixed index of
the other variable. Each row averages six pairs. `coupled`, `one`, `two` are
the coupled reference and the two thermal updates. `B` is the assumed earliest
mechanical readiness in free-fall exposure, `lambda` the imposed exit rate per
exposure. `low_q1` and `high_q1` are conditional birth probabilities at unit
eventual conversion. `delta_q1` is their signed high-minus-low difference
before rounding. `advance_Myr` is the mean low-minus-high release time on
uninterrupted paths. Table 1 selects `coupled`, `alpha=3`, `lambda=1` and
multiplies the difference by 100 and the advance by 1,000.

## Proposed 3D measurement · acceptance cases

[Design and expected results, §7](../joint-clock-design.md) · [Synthetic input and expected classifications](joint-clock-fixture.csv)

For each row enumerate the states compatible with each observation until
first exit. A missing or floor-censored sample admits any state. A cold
sample with unknown gravity admits cold alone or both. Evaluate overlap
and exit separately by 1 Myr. Use “yes” for all paths, “no” for none and
“unknown” otherwise. Compare each classification with the last two columns.
Sum the weights of yes rows, then of yes and unknown rows, for the two bounds.
These hand-built cases specify a future analysis test. They contain no
simulation measurements.

### Draft 2 · test coupled outcomes

Run `python3 -B check_joint_clocks.py` here with the Python standard library.
The [enumerator](check_joint_clocks.py) checks the eight original paths,
[12 additional paths](joint-clock-paths.csv) and 1,512 combinations of
earlier cooling, later cooling, readiness and exit times. In the new file
the times 0, 1, 2, 3 are sample indices. The final column requires **both**
events in the same first sampled episode, overlap strictly before exit.
Each verdict describes the whole set of feasible assignments to missing
samples. §7 of the design explains cases I and J.

In case I (`0, C, ?, B`), “no” for overlap **and** exit is exact on the
sampled grid. The one missing index can hold either event, never both.
In continuous time the parcel could overlap, exit and re-enter before
the final B observation. The grid result cannot exclude that history.

A `?` allows any state at that index. `C?` means known cold and dense with
unknown readiness. `F` allows any physical state from that save onward,
even if subsequent raw observations appear clean. Entry is dense by
construction. A first `D` ends the episode, so observations after it cannot
change that episode's verdict. The reference enumeration is for short
examples only. It neither reads native data nor certifies the
[collection tests](../joint-clock-collection.md).
