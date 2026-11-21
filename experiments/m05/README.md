# M05: real-data qualification and reader check

From the repository root:

    python -B experiments/m05/gate.py
    python -B -m unittest discover -s experiments/m05

The decision tool applies the requirements to explicit evidence recorded in the
assessment manifest. It does not discover file contents automatically, and
the unit-test success case is hypothetical. The recorded route result is
**no-go for the first-core comparison**.

The separate [Enzo prefix reader](ENZO-PREFIX.md) exercises actual AMR HDF5
sample arrays with a bounded transfer. Its [inventory](enzo-prefix-result.json)
passed a reader check on four late snapshots. The compressed archive bytes
are not bundled. See the [data-pilot note](../../docs/m05-data-pilot.md) for
the scientific requirements and the initial cutout specification.
