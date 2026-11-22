# Reproducing S01

Run from the repository root with Python, SciPy, NumPy and Matplotlib. The archive uses published figure readings, not native model snapshots.

```sh
export OPENBLAS_NUM_THREADS=1
python -m experiments.s01.benchmark --out /tmp/benchmark-results.json
python -m experiments.s01.structure --out /tmp/structure-check.json
python -m experiments.s01.plot /tmp/benchmark-results.json /tmp/benchmark.png
python -m unittest discover -s experiments/s01
```

To regenerate the figure readings, obtain the exact [arXiv v1 vector PDF](https://arxiv.org/pdf/astro-ph/0302345v1). The extractor validates its SHA-256 and uses PyMuPDF 1.26.6.

```sh
python -m experiments.s01.digitize_op03 /path/to/omukai-palla-v1.pdf --out /tmp/reference-curves.json
cmp /tmp/reference-curves.json experiments/s01/reference-curves.json
```

See the [S01 benchmark report](../../docs/s01-accreting-seed-benchmark.md).
