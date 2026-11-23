# Reproducing S05 bring-up checks

The [S05 report](../../docs/s05-stellar-engine.md) records both the GENEC fixed-mass controls and the MESA r26.04.1 Z = 0 accreting pilot, replays, post-hoc sensitivity checks, and preserved failed/stopped runs.

## GENEC fixed-mass smoke controls

Use Bash, GNU Fortran, make and the standard GNU utilities. These commands build pinned upstream GENEC in a new directory and run ten non-accreting evolutionary models at each of two metallicities. With one argument the script fetches the pinned source archive; supply an existing archive as the optional second argument to replay without fetching it again. The archive's SHA-256 is checked before extraction.

```sh
bash experiments/s05/engine_smoke.sh /tmp/genec-replay
```

Replayed native histories and initial profiles are in `genec-smoke-native.zip`. Their hashes and scope are recorded in `engine-smoke.json`. The script checks the model count and fails unless both native artifacts of each case match those recorded hashes. A different compiler may change native byte output; set `S05_ALLOW_NATIVE_DRIFT=1` to keep the model-count checks but only report mismatched hashes in `native-drift.sha256`. Such a run is not a byte-level reproduction. The script does not run a protostellar accretion case.

## Normalized growing-star export and MESA r26.04.1 pilot checks

For the S05 growing-star export, `validate.py` (commit `88d918b`) defines the version-1 normalized schema. It checks internal consistency of each snapshot and every adjacent interval, with no interpolation of missing central fuel budgets. The central H-1 budget and rate-extrema checks scale their tolerances to the exported quantities, not to fixed absolute floors that would exceed pre-ignition burning, so profiles and rates must be exported at full double precision. Pass the independent native artifact manifest to the receipt check; its keys are the provenance SHA-256 fields, and its values are distinct file paths relative to the supplied root. Real use requires Python 3.11 or later:

```sh
python3 -B -m experiments.s05.validate ~/mesa-runs/s05/saved-baseline/normalized-output.json
python3 -B -m experiments.s05.receipt ~/mesa-runs/s05/saved-baseline/normalized-output.json ~/mesa-runs/s05/saved-baseline/artifact-paths.json --artifact-root ~/mesa-runs/s05/saved-baseline
python3 -B -m unittest discover -s experiments/s05
```

Bulky MESA inputs/outputs are kept outside Git under `~/mesa-runs/s05/` (`pop3_baseline_cox`, `pop3_replay_cox`, `saved-baseline`, `pop3_accretion`, `pop3_refined_cox`, and `yixin/{yx_baseline,yx_meshonly,yx_timeonly,yx_dtcap10,yx_dtcap5,yx_energy,inputs-from-n100}`, where local `yixin/` copies exclude the rebuildable `star` binary, `.mesa_temp_cache`, and `make` objects). When comparing replayed MESA `LOGS/history.data` files across different calendar dates, compare from line 4 onward (`tail -n +4 LOGS/history.data | sha256sum`), because MESA writes the run date into header line 3. `yx_energy` is a diagnostics-only replay of the baseline; `python3 -I experiments/s05/mesa/encheck.py ~/mesa-runs/s05/pop3_baseline_cox ~/mesa-runs/s05/yixin/yx_energy ~/mesa-runs/s05/saved-baseline/normalized-output.json` recomputes its energy-error, central H-1 and energy-per-hydrogen figures and compares every shared `history.data` column with the baseline. Its energy and mixing columns are the independent evidence for the intrinsic-power and central-H-1 checks that `validate.py` passes by construction.

The small MESA inputs are in `mesa/`: `inlist_seed` and `inlist_baseline` with `run_star_extras.f90` and `run.f90` (the baseline), the variant inlists (`inlist_refined`, `inlist_meshonly`, `inlist_timeonly`, `inlist_dtcap10`, `inlist_dtcap5`), `run_star_extras_energy.f90` with `history_columns_energy_additions.list` (append to a copy of MESA's default `history_columns.list`) for `yx_energy`, the launch script used on `yixin`, and `export_s05.py`. `inlist_refined`, `inlist_timeonly` and `pop3_accretion` are failed or stopped attempts. `run_star_extras.f90` is adapted from MESA's work-directory template. Build with the pinned MESA and SDK, run `inlist_seed` then the chosen inlist (copy each to `inlist`), then export with `python3 experiments/s05/mesa/export_s05.py --help`. Rerunning the exporter on the saved baseline reproduces `normalized-output.json` byte for byte.

A schema or file-integrity pass is not an independently reproduced stellar model, does not replace S06's pre-frozen validation and convergence tests, and never assesses ignition. The unit test fixtures are explicitly synthetic.
