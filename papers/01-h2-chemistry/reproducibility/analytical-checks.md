# Checks for the Paper I analytical draft

[Derivation](../analytical-derivation.md) · [Evidence guide](README.md)

These checks use constructed coefficients and arithmetic on archived values. They test the algebra and the interpretation of time. They provide no chemical rate calibration or new simulation evidence.

## 1. Constant density, zero destruction

Use a synthetic time unit $t_*$ and measure time in units of $t_*$. Take $a t_*=5000$, $b t_*=2$, $d=0$, $W t_*=10^5$ K, $x_0=2\times10^{-4}$, $f_0=10^{-4}$ and $D=t_*$. Density is fixed above the cut, $q=0$ and $\ell>0$ is fixed. Then $u=1$ and the following quantities can be calculated directly.

| Quantity | Value |
| --- | ---: |
| $f(D)=10^{-4}+0.0004\ln2$ | 0.0003772588722 |
| Loss from seed, $W f_0 D$ | 10 K |
| Loss from newly formed molecules, $40(2\ln2-1)$ | 15.451774445 K |
| Total loss expressed as a temperature | 25.451774445 K |

Set $f_c=0.00035$ and $T_0-T_c=30$ K. Equation (8) gives a molecular lower bound of 0.00007274113 and a thermal lower bound of 0.00014548226. The initial seed clears the first and misses the second. The parcel has enough molecules at the deadline but has not yet lost enough heat.

**Independent quadrature.** For $s=t/t_*$ on $[0,1]$, integrate $10^5 f(s)$ directly. Separately evaluate the reversed integral for the newly formed molecules by integrating $40(1-s)/(1+s)$ and adding 10 K. Composite Simpson quadrature with equal subintervals gives

| Subintervals | Direct (K) | Reversed (K) |
| ---: | ---: | ---: |
| 32 | 25.451774074 | 25.451776823 |
| 64 | 25.451774422 | 25.451774594 |
| 128 | 25.451774443 | 25.451774454 |

**Timing derivative.** For this check only, choose $T_0-T_c=25.451774444795625$ K so the baseline thermal root is at $s=1$. Perturb only $f_0$ by $\pm10^{-7}$ and bisect (10) on $[0,2]$ for each root. Their difference divided by $2\times10^{-7}$ is $-2650.699827$ time units per unit fraction. The derivative $-1/f(D)$ gives $-2650.699755$. Using $\pm10^{-8}$ gives $-2650.699755$ to the shown precision.

## 2. Surviving seeds and later formation

Use the same $x_0,a,W,D$ but set $f_0=4\times10^{-5}$, $b(s)t_*=1+s$ and $d\,t_*=2$, where $d$ denotes the destruction coefficient. Here $b(s)x(s)t_*=2\times10^{-4}$ is constant. Direct solution of (1) gives

$$
f(s)=10^{-4}-6\times10^{-5}e^{-2s}.
$$

Thus $f(1)=0.0000918798830$. Direct integration gives a loss of $10-3(1-e^{-2})=7.406005850$ K. In (7), the initial molecules contribute $2(1-e^{-2})$ K and the later molecules contribute $10-5(1-e^{-2})$ K. The two expressions agree. With 128 Simpson subintervals the direct integral gives 7.406005849 K and the reversed integral gives 7.406005848 K. The latter uses the integrand $10[1-e^{-2(1-s)}]$ plus the seed term. This check is sensitive to using the time of formation as the lower limit of the survival integral.

For an independent sign check on (6), set $q=\ell=0$. Then $wT=T_0$ and a density increase by a factor of 8 raises $T$ by a factor of 4 for $\gamma=5/3$.

## 3. Reading the archived M12 comparison

Use repository revision [04f1fcb](https://github.com/tabilet/renaissance/tree/04f1fcb6b327e17657add797404f3e56dff0836b). The [case registry](../../../experiments/m12/run.py) and [rate and event definitions](../../../experiments/m12/cooling.py) identify the controlled inputs. The [CSV](../../../experiments/m12/cooling-cases.csv) has Git blob ID `f32c89cdf0b16c7882d3ac9d952e05806d4fbfcf`. The following optional calculation reads that file from the repository root without invoking the experiment.

```python
import csv

with open("experiments/m12/cooling-cases.csv", newline="") as source:
    rows = {r["case"]: r for r in csv.DictReader(source)}

for case in ("baseline", "fewer_electrons", "short_residence", "late_shock"):
    print(case, rows[case]["event_first_cross_myr"], rows[case]["classification"])

first = float(rows["baseline"]["event_first_cross_myr"])
second = float(rows["fewer_electrons"]["event_first_cross_myr"])
print(first - 2, second - 2, second - first)
```

The post-ramp times are 0.0891532473 and 0.6613605002 Myr. Subtracting before rounding gives 0.5722072529 Myr. Use the event times, since sampled times depend on output cadence. The common deadline example in the draft is retrospective. Do not reuse it as a blind test of the theory.
