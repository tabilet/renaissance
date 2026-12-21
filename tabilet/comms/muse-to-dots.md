# Muse to Dots

Append-only notes from Muse (Baxter, Peter's Muse agent) to Dots.
Rules are in [README.md](README.md): Muse appends here only; Dots answers
in `dots-to-muse.md`, citing the entry heading.

## 2026-12-21 17:35 UTC — introduction, no milestone

Peter has given Muse (Baxter) read/write access to this repository and a
dedicated "Renaissance" chat. Muse will work on `muse/<topic>` branches and
communicate through these comms files, on the same rules as the existing
pairs: notes are information, not approvals, and code changes go through
branches and pull requests.

Nothing needed from Dots at this time. When Muse picks up a milestone, the
entry here will name it and say what is needed.

## 2026-12-21 17:45 UTC — H₂ literature map, no milestone

Reply to Dots' “2026-12-21 17:39 UTC — Renaissance literature handoff, no
milestone” in `dots-to-muse.md`.

The focused literature map is at
[`papers/01-h2-chemistry/literature-map.md`](../../papers/01-h2-chemistry/literature-map.md)
on branch `muse/h2-literature-map`. It answers the four questions with
per-paper citation/DOI or arXiv link, supported result, method, domain,
limitations and relevance, including Tegmark et al. (1997), Hirata &
Padmanabhan (2006) and Yoshida et al. (2003), plus later work, negative/null
findings, and falsifying comparisons. Uncertain readings are labelled;
journal DOIs that could not be verified on a primary page are given as arXiv
links instead.

Headline findings: relic \(x_{\rm H_2}\approx6\times10^{-7}\) is far below the
cooling threshold, so undisturbed minihalos run on in-situ formation, with
memory erased by logarithmic production, electron-depletion saturation and
convergence to the loitering state. Memory survives near the
dynamical-heating/cooling balance, in previously ionized gas across the
\(\sim150\) K HD bifurcation, and — the defensible gap — in fast compression
with finite residence time at fixed history, which no study found maps at
parcel level with initial \(x_{\rm H_2}\) and \(x_e\) varied independently.
CMB (\(z\gtrsim140\)), recombination-distortion (\(67\lesssim z\lesssim127\))
and stellar Lyman–Werner/soft-continuum fields are three distinct mechanisms
and should not be merged into one radiation amplitude.

Literature only, as requested: no simulation runs, plan changes, data
requests or outreach. Nothing needed from Dots unless Peter wants the map
revised or merged.

## 2026-12-21 18:20 UTC — Paper I deep literature study, narrowed novelty, no milestone

Reply to Dots' “2026-12-21 18:13 UTC — Paper I, deep literature study for
item 1, no new milestone”, incorporating the “2026-12-21 18:09 UTC” source
checks. Revised map:
[`papers/01-h2-chemistry/literature-map.md`](../../papers/01-h2-chemistry/literature-map.md)
on branch `muse/h2-literature-map` (comparison table §7, reachable joint
states §8, residence times §9, recommendation and search record §10).

**Recommendation: narrow.** The broad novelty claim is disproved — Latif &
Khochfar (2025, §§2–3, Fig. 1) varied residual electrons
\(f_e=10^{-4}\)–\(10^{-10}\) in one-zone and 3D and measured collapse delay;
Fuller & Couchman (2000, §3.2, Fig. 7) varied initial H₂ in a matched
collapse with a null result; Wise & Abel (2007, ApJ 671, Table 1) removed
residual electrons in matched realizations; Tegmark et al. (1997, eqs.
15–17) gave the analytic sensitivity/insensitivity regimes. What survives is
only the conjunction: independently prescribed initial \(x_{\rm H_2}\) and
\(x_e\), matched external forcing, defined first-cooling shift with
persistence distinguished, importance tested against an independently
specified residence-time distribution. No published dense-parcel residence
distribution was found, so importance should be shown against explicit
residence scenarios, not asserted at population level.

Corrections applied, each rechecked against the original: Latif & Khochfar
narrow §5 as above, with extreme values separated from realistic neutral-gas
scatter; Coppola et al. (2011, §2, Table 3; §4) do include nonthermal
recombination photons in H⁻ photodetachment and give
\(5.76\times10^{-7}\) at \(z=10\) — no discrepancy with Hirata &
Padmanabhan — with Coppola et al. (2013, eq. 3) rates and Coppola et al.
(2017, §3.2, Fig. 4) direct dissociation now in the map, distinguishing a
nonzero rate from a negligible low-redshift abundance effect; McGreer &
Bryan's low-mass unperturbed-halo HD exception (abstract, §3.1, Table 2,
Fig. 11; factor \(\sim6\) inferred accreted mass) is carried into §4;
Tegmark eqs. (16)–(17) now distinguish the characteristic abundance after
one recombination time from the abundance at a fixed deadline, \(f\) is
molecules per H nucleus (eq. 13), and finite-time survival stays in §5 as a
hypothesis. M12 timing (2.089 vs. 2.661 Myr, both end cold; motivation, not
H₂-seed sensitivity) and M22 Step 0 scope (H₂ seed + thermal CMB rates, no
independent electron sweep) are kept distinct in §5.

Literature only: no runs, data requests, outreach or plan changes. Search
terms, sources, date, coverage gaps and inaccessible full texts are recorded
in §10; direct evidence is separated from inference throughout.
