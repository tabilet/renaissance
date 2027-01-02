# Run sheet: T2b, dense sampling window on yixin (plan section 4)

**Status:** written, not run. Runs only if T2 has an E1 event by z = 16, after Peter approves it
with T2 (prep plan §6 item 6). Otherwise it is not run and the miss rate is "not measured".

- **What it does:** restarts from T2's last kept or transition dump before its first sampled E1
  event and reruns about 10 Myr past that event with dumps every 0.275 Myr, on a grid that holds
  T2's 1.1 Myr points (`params/generator.t2b_plan`), reduced the same way, then downsampled to
  1.1 Myr to count the E1 and E2 transitions and resets that the 1.1 Myr record misses, relative
  to the 0.275 Myr window.
- **Inputs and hashes:** T2's restart dump by its SHA-256; the binary T2 ran, by its recorded hash (the patched build if T1 accepted the patch, else the unpatched build under plan §6.2's fallback censoring); this repository at the named commit; the parameter files for the window, hashed.
- **Commands:** `params/generator.t2b_plan` on T2's saves and first E1 time; `driver/chain.Driver`
  with role "T2b" over the window's saves, through `experiments/stg04_3d/driver/run.py`; the miss
  count from the reducer's records subsampled with `rebuild/rebuild.subsample`. The 8-hour cap
  (`WallCapS`) is a wall limit from launch to a verified finish, so StopCPUTime is set below it by
  `enzo_output.stop_budget` with `limit_s` = 8 h on T2's measured phases (startup, the sampled
  overshoot, the stopping tail and verification), and that stop's CPU-time dumps are reserved as
  `Config.stops` = `gates.StopPlan(1, n)`, with n from `enzo_output.max_cpu_dumps` on T2's cycle
  times. Those dumps are CPU-time dumps (`enzo_output.dumps_written`), never one of the window's
  0.275 Myr saves; a verified one is a restart point only, one that fails its check is kept as
  evidence.
- **Budget:** at most 8 hours wall from launch to a verified finish (`T2B_WALL_S`).
- **Cores:** as T2.
- **Outputs:** `/srv/kinet-data/renaissance/stg04-3d/t2b/`: the window's reducer and reference records, the miss counts and their
  definition, timings.
- **Returns on:** `local/stg04-3d-t2b`, with the records and SHA-256 sums.
- **Checks that pass or stop:** the launch and write gates, with the stop's CPU-time dumps
  reserved; T2b's own transient dumps, two at once; the watcher; the same failure rule as T2;
  the run's elapsed time against the 8 hours, every attempt charged.
- **Approval it waits for:** Peter, with T2.
- **Next:** the forecast and the choice rule.
- **Still to write before this sheet goes to Peter:** the T2 pieces it shares (`driver/run.py`'s T2 wiring, the Enzo
  snapshot reader and the segment-2 chunk adapter).
