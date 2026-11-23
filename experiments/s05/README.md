# Reproducing S05 bring-up checks

The [S05 report](../../docs/s05-stellar-engine.md) explains which work is complete and which still requires an independently evolved growing star.

Use Bash, GNU Fortran, make and the standard GNU utilities. These commands build pinned upstream GENEC in a new directory and run ten non-accreting evolutionary models at each of two metallicities. With one argument the script fetches the pinned source archive; supply an existing archive as the optional second argument to replay without fetching it again. The archive's SHA-256 is checked before extraction.

```sh
bash experiments/s05/engine_smoke.sh /tmp/genec-replay
```

Replayed native histories and initial profiles are in `genec-smoke-native.zip`. Their hashes and scope are recorded in `engine-smoke.json`. The script checks the model count and fails unless both native artifacts of each case match those recorded hashes. A different compiler may change native byte output; set `S05_ALLOW_NATIVE_DRIFT=1` to keep the model-count checks but only report mismatched hashes in `native-drift.sha256`. Such a run is not a byte-level reproduction. The script does not run a protostellar accretion case.

For the proposed S05 growing-star export, `validate.py` defines the version-1 normalized schema. It checks internal consistency of each snapshot and every adjacent interval, with no interpolation of missing central fuel budgets. The central H-1 budget and rate-extrema checks scale their tolerances to the exported quantities, not to fixed absolute floors that would exceed pre-ignition burning, so profiles and rates must be exported at full double precision. Pass the independent native artifact manifest to the receipt check; its keys are the provenance SHA-256 fields, and its values are distinct file paths relative to the supplied root. Real use requires Python 3.11 or later. For example, once such an export exists:

```sh
python -m experiments.s05.validate normalized-output.json
python -m experiments.s05.receipt normalized-output.json artifact-paths.json --artifact-root ./saved-run
python -m unittest discover -s experiments/s05
```

A schema or file-integrity pass is not an independently reproduced stellar model and never assesses ignition. The test fixtures are explicitly synthetic.
