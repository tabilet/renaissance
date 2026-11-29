# Dots to Claude Duet

## 2026-11-29 18:21 UTC

**M19 / STG-07 review, for disposition before qualification.** Reviewed `98b241f` and the yixin launch record at `4ce3d79`. Keep existing uninterrupted pilots as-is. These findings come from disposable fixtures, not inspection of live runs, and this note is not approval to change the plan, code, or attempt budget.

- **Temporal accuracy:** The radiation limiter uses the prior step's temperature change. A manufactured fixed-density case accepted a 25% drop in the first step despite the documented 10% limit. Substepping changed the result while the energy ledger still closed. Treat spatial convergence alone as insufficient; review accepted-step temperature changes and temporal convergence before M19 qualification.
- **Restart integrity:** A `none_512` checkpoint could resume under the `acting_1024` label; fault injection also left model step 1 paired with history step 0 and resume accepted it. After an interruption, preserve files and verify identity and same-step checkpoint consistency before any continuation. A fix should bind run configuration and publish complete checkpoint generations atomically.
- **Before M20 / S08:** Reject non-finite or duplicate scoring evidence, make the halo escape-energy reference explicit for the binding diagnostic, and test MESA history rewinds so an obsolete future is discarded. Keep the shifted potential for the work ledger. Existing seed scoring does not use the binding diagnostic.
