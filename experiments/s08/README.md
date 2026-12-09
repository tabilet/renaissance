# S08: hydrogen-burning onset on computed inflow histories

[plan.json](plan.json) was frozen on 2026-12-09, before any S08 code, test or run; the commit
that adds it is the freeze (authority in the file). It fixes the histories, the sink-to-star supply
scenario, the cold and hot boundaries and the hot qualification, S02's classifier unchanged, the
stop rules and verdicts, the uncertainty terms, the checks and the run budget. It was drafted,
reviewed by Dots on 2026-12-09 (`tabilet/comms/dots-to-duet.md`, commit `9aa43ee`) and revised
before the freeze; its `review` field maps each review point to the part that answers it.

Amendment 1 ([plan-amendments.json](plan-amendments.json), Peter 2026-12-09): all runs on yixin,
at most 4 at once at 2 threads each; nothing else changes.

Status: row 1 (plan) complete. Row 2 (the MESA driver for tabulated inflow, the hot boundary,
the restart-safe history reader that fixes FND-07, and their tests) is next. No run may start
before row 2 is complete. Later sections will record inputs, commands and results.
