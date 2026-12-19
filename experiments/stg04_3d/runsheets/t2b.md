# Run sheet: T2b, dense sampling window on yixin (plan section 4)

**Status:** written, not run. Runs only if T2 has an E1 event by z = 16, after Peter approves it
with T2 (prep plan §6 item 6). Otherwise it is not run and the miss rate is "not measured".

- **What it does:** restarts from T2's last kept or transition dump before its first sampled E1
  event and reruns about 10 Myr past that event with dumps every 0.275 Myr, on a grid that holds
  T2's 1.1 Myr points (`params/generator.t2b_plan`), reduced the same way, then downsampled to
  1.1 Myr to count the E1 and E2 transitions and resets that the 1.1 Myr record misses, relative
  to the 0.275 Myr window.
- **Inputs and hashes:** T2's restart dump by its SHA-256; T2's binaries; this repository at the
  named commit; the parameter files for the window, hashed.
- **Commands:** `params/generator.t2b_plan` on T2's saves and first E1 time; `driver/chain.Driver`
  with role "T2b" over the window's saves, `Config.stops` = `gates.NO_STOPS` (StopCPUTime is the
  8-hour cap), through `experiments/stg04_3d/driver/run.py`; the miss count from the reducer's
  records subsampled with `rebuild/rebuild.subsample`.
- **Budget:** at most 8 hours wall (`T2B_WALL_S`).
- **Cores:** as T2.
- **Outputs:** `/srv/kinet-data/renaissance/stg04-3d/t2b/`: the window's reducer and reference records, the miss counts and their
  definition, timings.
- **Returns on:** `local/stg04-3d-t2b`, with the records and SHA-256 sums.
- **Checks that pass or stop:** the launch and write gates; T2b's own transient dumps, two at
  once; the watcher; the same failure rule as T2.
- **Approval it waits for:** Peter, with T2.
- **Next:** the forecast and the choice rule.
- **Still to write before this sheet goes to Peter:** `experiments/stg04_3d/driver/run.py` (shared
  with T2).
