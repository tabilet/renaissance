# S07 claims table: does the stellar lane add a new result?

Literature gate for the stellar lane, specified in
[stellar-milestones.md](../../tabilet/memory-bank/stellar-milestones.md#s07---decide-whether-the-stellar-lane-adds-a-new-result).
No solver was run for it. Part 1 was frozen and committed before any search.
Later parts may add to this file; Part 1 changes only by a dated amendment.

## Part 1. Frozen rules (2026-11-23)

### 1.1 What was already known at the freeze

The rules are pre-declared but not blind. Known before the freeze:

- the [gap audit](s-lane-gap-audit.md) and its notes, read in full or in part
  while these rules were written;
- the S05 pilot and its replays: CNO power exceeds pp at 41.50 M☉,
  L_nuc/L_intr passes 0.5, 0.9 and 1.0 at 42.22, 42.77 and 43.08 M☉, and the
  radius minimum is at 58.74 M☉. These are development data and are never
  scored against `U`;
- from the audit, that no source was found for C13, C14 or E18, and that only
  Sakurai et al. 2015 was found as a matched-mass burst test;
- from general knowledge, unverified, that Ekström et al. 2010 varied the
  3-alpha resonance in static Population III models. It is therefore a seed
  paper for C2, not a search discovery.

No lookup of any kind was made for S07 before this commit.

### 1.2 Numbers

- **`U`**, the minimum interesting change in onset mass, is the larger of 20% of
  that mass (Peter, 2026-11-23) and three times the numerical shift from S06's
  frozen tests. The S06 term does not exist yet. S07 scores no track.
- **Run budget for G2: 20 stellar-evolution runs per candidate.** This is the
  executor's default, the top of the unchecked 12–20 estimate in the planning
  note. Peter was offered it and has not chosen a number.
- **Hot outer boundary: out of scope.** Also the executor's default, offered to
  Peter and not chosen. C3 therefore cannot pass G2.
- Either default may be replaced by Peter. A replacement made after the search
  starts is recorded as an amendment, and every decision is recomputed.

### 1.3 Candidates

C1–C5 and their "uninteresting if" conditions are those in the S07
specification, unchanged. The radius minimum alone cannot carry C1.

### 1.4 Reading depth and citation status

| Code | Meaning |
|---|---|
| D0 | Metadata only |
| D1 | Abstract read |
| D2 | Full text obtained; keyword search of the whole text and the matching passages read |
| D3 | Full text obtained; methods, results and conclusions read, plus the D2 keyword search |

A row is **decisive** if changing it would change a G1, G2 or G3 result. Every
decisive row needs D3 (the specification's full-text reading) and a verified
citation: authors, year, title, journal, volume and page or article number, DOI
and arXiv ID agree between arXiv and Crossref, or a field is marked "none" after
a check. A paper whose full text cannot be obtained cannot be decisive; if it
could defeat a candidate, that candidate is not scored.

### 1.5 Independence

As in the audit: lineages are OMK, TM, NU, GEN, KEP, MESA-LY, MESA-HWW, MESA-PO,
PAD, and others as found. Two papers corroborate only if they use different
codes and share no author. Different codes with shared authors count as partly
independent and do not corroborate. Shared input physics (opacity, rates) is
noted and does not by itself remove independence.

### 1.6 Seed papers

Forward citations are collected for those marked F. Identifiers come from the
audit unless marked "memory", which are unverified search targets.

| Candidate | Seed papers |
|---|---|
| C1 | Omukai & Palla 2003 (F), Omukai & Palla 2001, Tan & McKee 2004, Hosokawa & Omukai 2009a (F), Hosokawa, Omukai & Yorke 2012 (F), Ohkubo et al. 2009 (F), Haemmerlé et al. 2013, Haemmerlé et al. 2018a (F), Nandal et al. 2023 (F), 2024b, 2025, Lee & Yoon 2016 (F), Herrington et al. 2023, Sharda et al. 2025, Murphy et al. 2021, Marigo et al. 2001, Ekström et al. 2008, Larkin et al. 2023 |
| C2 | Ekström et al. 2010 (memory, F), Ohkubo et al. 2009, Hosokawa et al. 2011, Ekström et al. 2008, Marigo et al. 2001; Siess, Livio & Lattanzio 2002 (memory); rate papers: Caughlan & Fowler 1988, NACRE (Angulo et al. 1999), NACRE II (Xu et al. 2013), Fynbo et al. 2005, Ogata et al. 2009, Nguyen et al. 2012, Kibédi et al. 2020, and later measurements of the Hoyle-state radiative width (all memory) |
| C3 | Omukai & Palla 2003 (F), Hosokawa, Omukai & Yorke 2012 (F), Hosokawa & Omukai 2009a (F), Haemmerlé et al. 2018a (F), Lee & Yoon 2016 (F) |
| C4 | Sakurai et al. 2015 (F), Sakurai et al. 2016, Hosokawa et al. 2016, Smith et al. 2012, Nandal et al. 2023 (F), Woods et al. 2021, Vorobyov et al. 2013, Matsukoba et al. 2021 |
| C5 | Hosokawa et al. 2011, Hosokawa et al. 2016, Hirano et al. 2014, Meziani et al. 2026 |

### 1.7 Services and queries

Services: the arXiv API and arXiv full text, INSPIRE-HEP, Crossref, OpenAlex,
Semantic Scholar, NASA ADS if Peter supplies access, and publisher open-access
pages. Queries carry bibliographic terms only, with no personal or project
details. Forward citations are the union of every index that answers.

ADS access was supplied on 2026-11-24 (SciXplorer token, kept outside the repository)
and the forward-citation check of Omukai & Palla 2003 is done (3.7), so decisions are
no longer provisional for that reason.

arXiv API topic queries, first 100 results each by relevance:

| ID | Query |
|---|---|
| T1 | `abs:"Population III" AND abs:accreting AND abs:protostar` |
| T2 | `abs:"Population III" AND abs:"main sequence" AND abs:accretion` |
| T3 | `abs:primordial AND abs:protostar AND abs:"hydrogen burning"` |
| T4 | `abs:"triple alpha" AND (abs:"Population III" OR abs:primordial OR abs:"metal-free" OR abs:"zero metallicity")` |
| T5 | `abs:"triple-alpha" AND abs:"reaction rate" AND abs:stellar` |
| T6 | `(abs:"Hoyle state" OR abs:"triple-alpha") AND abs:"radiative width"` |
| T7 | `(abs:"episodic accretion" OR abs:"variable accretion" OR abs:bursts) AND (abs:"Population III" OR abs:primordial) AND abs:star` |
| T8 | `abs:"accretion history" AND (abs:"Population III" OR abs:primordial OR abs:supermassive) AND abs:star` |
| T9 | `abs:MESA AND (abs:"Population III" OR abs:"metal-free") AND abs:accretion` |
| T10 | `abs:"critical accretion rate" AND (abs:primordial OR abs:"Population III" OR abs:supermassive)` |
| T11 | `(abs:"cold accretion" OR abs:"hot accretion" OR abs:"accretion shock") AND (abs:primordial OR abs:"Population III" OR abs:supermassive) AND abs:star` |
| T12 | `abs:birthline AND (abs:"Population III" OR abs:primordial OR abs:"metal-free")` |
| T13 | `abs:"zero-age main sequence" AND abs:definition` |

Follow-up queries found necessary later are allowed, are logged as
"follow-up", and never remove a T-query result.

### 1.8 Screening

Every unique hit is screened on title and abstract. Keep it if it (a) computes
the interior of an accreting star of zero or primordial metallicity, (b)
compares burning-onset or arrival criteria, (c) varies the 3-alpha rate in a
star, (d) measures or evaluates the 3-alpha rate near 10⁸ K, (e) compares
accretion histories on a stellar model, or (f) compares burning onset with the
end of gas supply. Exclusions are counted by reason. A kept paper that could
meet an "uninteresting if" condition, or support a decisive row, is read to D3;
other kept papers to at least D1. Excluding an unread paper that could defeat a
candidate is not allowed.

### 1.9 G1, G2 and G3 per candidate

**G1** fails if any paper read to D3 meets the candidate's "a prior study
already" condition. It passes as single-source when one paper or group is the
only prior and the test would isolate a named cause. Otherwise it passes with
the search limits stated.

**G2** passes if the runs S06, S02 and S03 specify can measure the result with
MESA r26.04.1, a cold boundary and a 1 M☉ seed, within the run budget, and no
departure of that setup blocks attribution. Run counts are estimates and are
labelled so.

- C1: the criteria are evaluated on the same track, so the boundary and seed act
  on all of them. The measurement must use rates not run at the freeze.
- C2: needs a documented rate control in MESA r26.04.1.
- C3: fails under 1.2.
- C4: the pair shares boundary and seed. Attribution requires that the burst
  effect not depend on the retained heat that a cold boundary fixes at zero; if
  the literature shows it does, C4 fails G2 for that named cause.
- C5: fails while the M13→M14 bridge is unresolved.

**G3** passes if a reportable outcome remains after applying the frozen
"uninteresting if" conditions to what the literature shows:

- C1: at least one pair of criteria, each used by two or more independent
  groups, and neither the radius minimum alone, could differ by `U` or more.
- C2: the published rate uncertainty near 10⁸ K could move onset by `U` or more
  on a stated scaling, or a bound would improve a published one. Otherwise it
  fails.
- C4: an effect of `U` or more is not already excluded by a corroborated result.
- C3 and C5: scored for completeness; they cannot pass G2.

A scaling estimate used in G3 is labelled as an estimate, gives its inputs, and
is never a result.

### 1.10 Decision

Go, rescope, no-go and not scored are as in the specification, applied in this
order: not scored if a required search, reading or verification is missing for
a candidate that could change the outcome; then go; then rescope; then no-go.
A separate read-only pass rechecks every decisive and single-source row,
recomputes each decision and looks for a counterexample. The executor makes it;
it is not an independent review.

### 1.11 Amendments

1. 2026-11-23, after the search: a departure from 1.8, not approved by Peter. Rule
   1.8 asks for a title-and-abstract screen of every hit and exclusion counts by
   reason. Neither was met. Titles were read for all 1,241 hits. Abstracts were
   tested by pattern, and 54 were read in full outside the papers obtained. No
   count by reason exists, because no hit was sorted by reason. This amendment
   records the gap; the executor does not waive it. Under 1.10 an unmet search
   requirement leaves a candidate not scored if it could change the outcome.
   The first text of this entry (commit `1221a27`) was wrong: it said the
   matching abstracts had been read and D3 reading was done.
2. 2026-11-23, on defaults. Peter was offered a run budget of 20 and the
   exclusion of a hot boundary before the freeze and then asked for S07 to
   proceed. Neither is recorded as Peter's choice.
3. 2026-11-24, approved by Peter: the order of the remaining work, and a
   narrower screen than 1.8. First the papers that could be decisive for C1 are
   read to D3. Then the ADS forward-citation check of Omukai & Palla 2003 is
   made. Only if C1 survives both are two further steps taken: reading the
   abstracts of the second-pass hits rejected on title alone (289 less the 56
   chosen, about 230), and a full-text search of the most relevant accreting-star
   papers for how they define onset. The hits that matched neither keyword test
   (1,241 less 289 less 38 held, 914, of which 38 have no abstract) are not
   screened further. This replaces 1.8's requirement for those hits, after the
   search and with the hit list known. It does not touch 1.3, 1.9 or 1.10. A
   C1 decision must state that a study worded unusually could be among the 914.
   No count of exclusions by reason is made for them.
4. 2026-11-24, evidence rule set by Peter after the search: many papers can
   confirm a point; one paper may be right, mistaken or over-estimated; a point
   claimed as important that has had no further support for a few years is
   likely not standing and is not used. The executor's reading, offered to Peter
   and not yet confirmed:
   - a finding is usable when two independent groups (1.5) support it;
   - from one group, five years or older, with no independent support found, it
     is **unsupported**: not used for or against any gate;
   - from one group and newer, it is **too early**: reported, never decisive
     alone;
   - unsupported does not mean false. In a small field it may mean nobody has
     looked, and the check needs forward citations;
   - a paper still counts as a record that a test was made. On its own it makes
     a prior single-source and does not fail G1, as the specification's
     corroboration rule says. This overrides "any paper" in 1.9 for G1.
5. 2026-11-24, Peter on amendment 4: "if a finding gets an independent support by
   different author, we can use it". For the use of a finding this replaces
   1.5's requirement of a different code: support counts when it comes from
   different authors, with none shared. The executor's reading is that support
   must be that group's own calculation or measurement of the same point;
   repeating or citing the claim is not support, and a shared code is noted.
   1.5 is otherwise unchanged. The five-year limit is still unconfirmed.
6. 2026-11-24, approved by Peter: a reading of the saved S05 pilot histories, to
   replace only the executor's 7–29% share-against-fuel estimate, at 1.1025 × 10⁻³
   M☉/yr. No solver is run. It is not a C1 result and no track is scored against
   `U`. It is not blind: 1.1 lists the pilot's share masses, and the executor had
   used the report's central hydrogen at 100 M☉ (0.74425) to guess 11–15%.
   Method, fixed before the values were read:
   - files: `LOGS/history.data` of `pop3_baseline_cox`, `yx_meshonly`,
     `yx_dtcap10`, `yx_dtcap5`; `yx_energy` if its settings differ from the
     baseline only in energy bookkeeping, reported separately;
   - share marks: first mass where `10^log_LH / L_intrinsic` reaches 0.8 and stays
     there to the end of the file (Hosokawa & Omukai 2009b), and where
     `L_nuclear_net / L_intrinsic` first reaches 1.0 (Ohkubo et al. 2009's L ∼ L_n
     read as equality). Share marks are found above 20 M☉;
   - fuel marks: first mass where `center_h1` is at or below 0.753 × 0.999
     (Sharda 2025) and 0.753 − 0.001 (Nandal 2025), and stays there;
   - linear interpolation between saved rows; shift = (fuel − share) / share for
     all four pairs, per run; numerical spread = the range over the four runs;
   - what it means: all four shifts under 15% in every run, share against fuel
     gives no support to G3 at this rate; all over 25%, it gives support as an
     estimate; otherwise it straddles. Whichever it is, nothing follows for
     other rates, codes or boundaries.
7. 2026-11-24, Peter: astrophysics explains observations with physical laws,
   models are complicated, researchers "had to make 'assumptions'", mistakes are
   common, and "you can't judge assumptions and may even not know such assumptions
   by reading papers' abstracts". The executor's reading, not yet confirmed: titles
   and abstracts only find papers; before a finding is used, its assumptions are
   listed from the full text; support under shared assumptions is support only
   under them; and a support claim names the rate, boundary and mark in each paper.
   This also applies to the project's own runs. It does not replace the approved
   abstract step, which is still Peter's decision.
8. 2026-11-24, Peter: "there are some ways to judge conclusions of papers:
   independent report by different authors (hopefuly they were not superviosr-student
   relationship), or reference by certain amount of other studies (depending on year
   of publication and current research directions)". This adds citation by other
   studies as a second way and a tie check to the first. Not yet confirmed, the
   executor's reading:
   - ties: shared authors end independence; a supervisor and student, or recent
     co-authors, make it weaker, recorded as "linked" and not counted alone. Only
     ties seen in the papers or public records are recorded, none from memory;
   - citations: counts are compared within publication year and field, using
     OpenAlex's normalised percentile. Top 10% is "widely referenced"; fewer than
     two years since publication is too early. Both numbers are executor defaults,
     fixed before the percentiles were fetched, but raw totals for eight of these
     papers were already seen (Part 2);
   - a citation count is about the paper. For a finding, the citing studies must use
     that finding, so some are read; self-citation by the same group is not counted.
9. 2026-11-24, Peter's answers:
   - authors: "you may assume authors are independent if most of author names are
     different", and "we can come back to judge how reliable a point from other
     researches is based on how it affects our point". The executor's reading: for
     each of the two papers, more than half of its authors are not on the other.
     This replaces 'none shared' in amendment 5 and 'linked' in amendment 8, which
     stays only as a note. Where the two papers' shares differ, the case is named;
   - citations: the 10% line may be too strict and a paper with fewer references can
     be accepted; a point still needs citing studies that use it. No new line is
     set, because the percentiles have now been seen: they are reported, not a
     pass mark;
   - the age limit is ten years ("maybe 10 years?"), replacing five;
   - step 3 is replaced: titles and abstracts of all 1,241 hits, including the 914,
     only find papers that model the interior of an accreting zero-metal star. Those
     are read in full and their assumptions listed. Inclusion, fixed before the
     screen: the paper itself computes stellar structure or evolution of a
     zero-metal star while it accretes; a paper that takes its track from another
     paper is listed as using it, not read in full;
   - strict or loose for C1 answered in 10.
10. 2026-11-24, Peter on strict or loose: "if it is uncertain but could match our
   direction, use it". The executor's reading, confirmed by Peter the same day: where a rule's
   wording is uncertain, the reading that keeps a candidate alive is used, so C1 is
   read strictly (it fails only if a paper makes the same comparison). This keeps a
   question to test. It does not make an uncertain finding evidence for the gates,
   which stays with amendments 4–9, and uncertain findings against a candidate are
   recorded in the same way. The preference was formed after the evidence was seen.
11. 2026-11-24, Peter: "if 335 paper citations, it is okay to accept". OP03 (335
   citing papers in SciXplorer) is accepted as a paper. The executor's reading, not yet
   confirmed: its stated conclusions are used as reported, with its assumptions
   attached. The 40 M☉ ignition mass is the project's own figure reading (audit
   problem 11) and is not part of that. No general citation line follows from this.
12. 2026-11-24, Peter: "let's drop lee & yoon 's paper" (Lee & Yoon 2016). It is used
   neither for nor against any candidate. Reasons consistent with the evidence rule:
   one group, ten years old, 20 citing papers by OpenAlex, and its large gap is a
   star that fails to join. The choice was made after its result was seen, and it
   was the only published gap above `U`. The executor's reading, not yet confirmed:
   the paper stays listed as existing, so it can still be named when a claim that
   "no one has run this" would otherwise be made (audit problem 15).
13. 2026-11-24, Peter: "I can manully drop any paper". Peter may drop any paper at any
   time, with or without a reason. Each drop is recorded with its date and whether
   the paper's result was already known; a dropped paper counts neither for nor
   against any candidate.
14. 2026-11-24, Peter: "I would accept the above 4 papers" (Umeda 2016, Haemmerlé 2019,
   the Hosokawa 2019 chapter, Inayoshi 2013), after their results were known. As for
   OP03 (amendment 11), what is accepted is their stated conclusions with their
   assumptions. Acceptance does not make them independent of each other or of HOY12.
15. 2026-11-24, Peter answered "yes" to: should C1 include fast growth (about 0.01–1
   M☉/yr), as a question only, by reading Haemmerlé 2018a (1705.09301), Hosokawa 2013
   and Umeda 2016 (1609.04457) for both marks and then scoring, with the other six
   papers of 3.8 left partly read. Made after the two marks in 1711.09916 and some
   onset values of these papers were known, so it is not blind. Frozen before the
   new reading:
   - From each paper take, per rate: the mass and the stated threshold for (a) burning
     starting or becoming efficient, (b) the burning halting core contraction, and any
     further mark (convective core, burning share of the luminosity, T_c plateau).
   - Values stated in the text or tables are quoted. A value read off a figure is
     labelled an estimate and carries no weight by itself.
   - The G3 wording for C1 is unchanged: both marks must be used by at least two
     independent groups (amendment 9), and the pair must be able to differ by `U` on
     one accreting Z = 0 track. A difference between codes or papers is not a
     difference between criteria.
   - G1 and G2 wording is unchanged. G2 asks whether MESA r26.04.1 with a cold
     boundary and a 1 M☉ seed can measure it within 20 runs at these rates, which
     the papers may bear on.
16. 2026-11-24, correction to 15. Peter: "I meant `should C1 include fast growth (about
   0.01–1 M☉/yr)`? yes". The approval is that C1 includes fast growth, and no more.
   "As a question only", the reading list, scoring next and leaving six papers partly
   read were the executor's recommendation and are not approved by it. The reading rule
   in 15 stands as the executor's method. Scoring and the six papers stay open questions.
   The evidence rules are unchanged. No S06 or S02 scope changes by this.
17. 2026-11-24, Peter, "1: yes; 2: no": (1) the six papers of 3.8 may stay partly read,
   with the executor's stated intention to read 1711.09916 fully; the other five are
   listed as not fully read. (2) Not scored now: first finish the C2 and C4 reading and
   read Hosokawa 2013 (1308.4457) and 1711.09916 fully.
18. 2026-11-24, Peter: "if you continuously asking me questions, we could not finish the
   project nor even the milestone". The executor's reading: the reading condition in 17
   (2) is met (3.3, 3.8), so it scores without asking again. This is not recorded as
   Peter's choice of any default: 20 runs and no hot boundary stay the executor's, and
   Peter may replace either, with every decision recomputed (1.2).

## Part 2. Search log (2026-11-23)

Raw results are kept outside the repository in
`~/.local/share/renaissance-s07/search/`; the papers read are in
`~/.local/share/renaissance-s07/papers/`.

| Source | Result |
|---|---|
| arXiv T1–T13 (hits): T1 41, T2 16, T3 1, T4 7, T5 15, T6 5, T7 201 (first 100 taken), T8 24, T9 3, T10 8, T11 29, T12 0, T13 3 | 236 unique |
| INSPIRE citations: Omukai & Palla 2003 247, Hosokawa & Omukai 2009a 136, Hosokawa et al. 2012 135, Ohkubo et al. 2009 82, Nandal et al. 2023 18, Ekström et al. 2010 33 | Every record INSPIRE returned was taken for these six; its astronomy coverage is incomplete. Haemmerlé et al. 2018a, Lee & Yoon 2016 and Sakurai et al. 2015 were not found in INSPIRE |
| OpenAlex citations: 200 (cut off) for Omukai & Palla 2003, Hosokawa & Omukai 2009a and Hosokawa et al. 2012; 141 Ohkubo, 197 Haemmerlé 2018a, 30 Nandal 2023, 18 Lee & Yoon, 99 Sakurai | OpenAlex reports 390, 481 and 216 for the first three; a second page was refused without a key, so those lists are truncated |
| Semantic Scholar citations | 43, 273, 118, 81, 110, 10, 11, 69 in the order above (Omukai & Palla to Sakurai) |
| NASA ADS (now SciXplorer) | Done 2026-11-24 by API with Peter's token: OP03 335 citing papers, HO09a 403, HOY12 194, all fetched (3.7). Page requests get a bot challenge, not worked around |
| Follow-up arXiv F1–F9 (onset, ignition, variable accretion, fuel, boundary) | 34 hits not already held; F2 and F5–F9 returned nothing |
| Follow-up arXiv, 3-alpha and Hoyle state | Nine small queries: three on rate calculations, six on the radiative branching ratio, including arXiv:2406.00397, obtained afterwards |
| Crossref | Bibliographic checks for the citation table, not a search |
| SciXplorer citations, 2026-11-24, for nearest priors (587 unique): Sakurai15 88, Sakurai16 72, Hosokawa16 254, Smith12 50, Woods21 40, Nandal23 32, Herrington23 45, Hosokawa13 307 | All fetched: every citing record of each |
| SciXplorer citations, 2026-11-24, six more: Ekstrom10 36, Ohkubo09 113, Haemmerle18a 188, Sharda25 19, Nandal2309 19, Nandal24b 26 | All fetched; 768 unique over both lists, 24 without an abstract. Screening and its limits are in 4.5 |
| arXiv and Crossref, 2026-11-24 | Single papers: C4, C1 and 3-alpha readings of Part 3, and the review's checks (Ogata 2009 by author; DOIs of Ogata 2009 and Rana 2024) |

Union of the T queries and forward citations: 1,241 unique hits, 41 without an
abstract. F and later queries are not in that union.

Screening was done in two passes:

1. Titles of all hits were read. A keyword test on title and abstract flagged
   201. From these and the seed papers, 42 papers were obtained.
2. A second pass took the flagged hits plus every hit whose title or abstract
   had both a primordial-star and a stellar-interior term, less the papers held:
   289 hits. Their titles were reread and 56 were chosen for their abstracts;
   two of those have none, so 54 abstracts were read. Six more papers were
   obtained, making 48. Paulsen et al. 2025 (arXiv:2406.00397) came later from the
follow-ups, making 49.

The second pass found papers the first had missed and that bear on C1: Yoshida
et al. 2006 (arXiv:astro-ph/0606106) and Hosokawa & Omukai 2009b
(arXiv:0906.1607). A definition search run line by line had also missed
Nandal et al. 2025's fuel definition, which wraps across lines. It was rerun on
unwrapped text. Other misses are therefore possible.

Limits: English, arXiv-indexed and mostly post-1995 coverage; ADS only by forward citation (3.7); one
author's reading; the search cannot show that no study exists.

## Part 3. Citations, depth and findings (2026-11-23 and 24)

Nothing here is a decision; decisions are in Part 4. The papers that could be decisive for C1 were read
to D3 on 2026-11-24 ("D3" below); for C2 and C4 the depths are in the C2 and C4 readings of 3.3. Correction, 2026-11-24: when D3
was first recorded, parts of its introduction, 3.1.1, 3.1.5 and conclusions had
not been read. They since have been, and D3 holds for the text and captions; its
plotted curves were not digitized here.

### 3.1 Papers that bear on a candidate

"Checked" means title, authors, journal, volume, pages and DOI match Crossref.

| Paper | Citation | Depth | What it shows |
|---|---|---|---|
| Omukai & Palla 2003 (OMK) | ApJ 589, 677, 10.1086/374810, astro-ph/0302345; checked | D3 | Shock boundary, 0.01 M☉ seed. Circles mark CN onset on each track; the mark has no stated threshold. At ½ and ¼ fiducial the track reaches the ZAMS at "∼50 M☉". With the variable ABN rate, hydrogen ignites at about 90 M☉ and the star relaxes to the ZAMS shortly after 95 M☉; the radius minimum, about 50 M☉, is not onset. Fig. 4 plots the pp and CN contributions beside interior luminosity for ¼ and fiducial rates, and Figs 2–3 hatch regions where burning exceeds 10% of the mean L*/M*. The conclusions say only the CN cycle has significant consequences for the evolution |
| Yoshida et al. 2006 (OMK code) | ApJ 652, 6, 10.1086/507978, astro-ph/0606106; checked | D3 for 5.6 and 6, the stellar part; rest D2 | Marks CNO onset on accreting Z = 0 tracks; contraction halts around 100 M☉ at the fiducial rate, ZAMS at ∼60 M☉ at one third of it |
| Hosokawa & Omukai 2009b (OMK) | ApJ 703, 1810, 10.1088/0004-637X/703/2/1810, 0906.1607; checked | D3 | Defines ZAMS arrival as hydrogen power at 80% of L*, marked on tracks including Z = 0 (≃100 M☉) |
| Hosokawa, Yorke & Omukai 2010 (OMK) | ApJ 721, 478, 10.1088/0004-637X/721/1/478, 1005.2827; checked | D2 | Same 80% mark; estimates arrival from t_acc ≃ t_KH,ZAMS as 30.5 M☉ (Ṁ/10⁻³)^0.645 for solar ZAMS relations |
| Hosokawa, Omukai & Yorke 2012 (OMK) | ApJ 756, 93, 10.1088/0004-637X/756/1/93, 1203.2613; checked | D3 | Marks both t_KH = t_acc and the start of central hydrogen burning on the same Z = 0 tracks; at 10⁻³ the radius follows the ZAMS relation for M ≳ 50 M☉. Hatches H burning above 0.1 L*/M*. At 0.1 M☉/yr t_KH = t_acc at about 40 M☉ and burning starts soon after 600 M☉ |
| Ohkubo et al. 2009 (NU) | ApJ 706, 1184, 10.1088/0004-637X/706/2/1184, 0902.4573; checked | D3 | Main sequence starts at L ∼ L_n, "approximately the turning point in the stellar radius"; tracks then follow non-accreting main-sequence points. Fig. 3 marks the start of contraction (t_acc ∼ t_KH) and the start of the main sequence on one track; no mass table for either. A 1.5 M☉ seed |
| Nandal et al. 2024b (GEN) | A&A 689, A351, 10.1051/0004-6361/202449562, 2407.06994; checked | D3 | Cold boundary; joins the ZAMS at 60 M☉ at 10⁻³ and about 120 M☉ on Yoshida-type rates; marks start and end of core hydrogen burning. **Table 1 compares the joining mass on the track with the mass from t_form = t_KH: 3.5 against 4.24, 8 against 10, 20 against 22 and 60 against 35.68 M☉ at 10⁻⁶ to 10⁻³**, and calls the last a significant discrepancy. The second number uses L and T_eff at the joining point. A keyword search had missed it. Core burning start has no stated threshold |
| Lee & Yoon 2016 (MESA-LY), **dropped by amendment 12** | ApJ 820, 135, 10.3847/0004-637X/820/2/135, 1603.02690; checked | D3 | Cold boundary, 0.2 M☉ seed; joins the ZAMS relation at about 30 M☉ at ≤10⁻³; at 4 × 10⁻³ it does not, and core hydrogen burning starts at about 65 M☉. Repeats Smith's history to 20 M☉. The run stops at 100 M☉ without joining, so ignition and joining are at least 35 M☉ apart on that track. Its burning zones are drawn above 50 erg/g/s |
| Sharda et al. 2025 (MESA) | MNRAS Lett. 541, L1, 10.1093/mnrasl/slaf043, 2501.12734; checked | D3 | Accreting Z = 0 tracks; ZAMS when 0.1% of central hydrogen is used. Seed 1 M☉; all three histories reach ZAMS at about 1.3 × 10⁴ yr and 90–100 M☉. No other onset mark is given |
| Nandal et al. 2025 (GEN) | A&A 701, A262, 10.1051/0004-6361/202555878, 2506.08268; checked | D3 | Main sequence begins when X_c has fallen by 10⁻³, after accretion ends and for 10³–10⁴ M☉. States that a classical ZAMS is not well defined above about 1000 M☉; the reference ZAMS is the hottest point after accretion stops |
| Haemmerlé et al. 2013 (GEN) | A&A 557, A112, 10.1051/0004-6361/201321359, 1306.5871; checked | D2 | ZAMS when central hydrogen has fallen by 3‰; solar composition |
| Smith et al. 2012 (OMK code) | MNRAS 424, 457, 10.1111/j.1365-2966.2012.21211.x, 1112.4157; checked | D3 | Variable rate against its mean at 2.4 × 10⁻³ and 10⁻³; tracks converge once contraction to the main sequence starts. Hot accretion. **Both tracks end at 20 M☉ while still contracting (Figs 2–3), so hydrogen burning is not reached**; the statement that the star reaches the main sequence at the same stage rests on the radii converging by 20 M☉. Fig. 6 (same code) shows cold accretion from 2.5 M☉ lowers the peak radius |
| Ekström et al. 2010 (GEN) | A&A 514, A62, 10.1051/0004-6361/200913684, 0911.2420; checked | D3 for the stellar part and discussion; rest D2 | Static 15 and 60 M☉ Z = 0 models with a varied 3-alpha rate |
| Eriksen et al. 2020 | PRC 102, 024320, 10.1103/PhysRevC.102.024320, 2007.15374; checked | D3 | E0 branching 7.6(4) × 10⁻⁶ (own 8.2(5) averaged with four older values); with the older Γ_rad/Γ 4.03(10) × 10⁻⁴ a width of 3.28(20) meV, −11%. Says this "would not significantly change our astrophysical models" |
| Kibédi et al. 2020 | PRL 125, 182701, 10.1103/PhysRevLett.125.182701, 2009.10915; checked | D3 | 5.1(6) meV, +34%; asks for confirmation |
| Luo et al. 2024 | PRC 109, 025801, 10.1103/PhysRevC.109.025801, 2310.18475; checked | D3 for method, results and conclusion | Branching ratio 4.0 × 10⁻⁴; says the Kibédi value may be excluded |
| Rana et al. 2024 | PLB 859, 139083, 10.1016/j.physletb.2024.139083, 2311.08781; checked | D3 for method, results and conclusion | 3.75(40) meV, or 3.30(26) with Eriksen's E0; against the 34% increase |
| Sakurai et al. 2015 (OMK; Yorke & Bodenheimer code) | MNRAS 452, 755, 10.1093/mnras/stv1346, 1505.03954; checked | D3 | Four burst patterns against a constant rate at the same mean, 0.1 M☉/yr; no onset mass (3.3) |
| Sakurai et al. 2016 (OMK) | MNRAS 459, 1137, 10.1093/mnras/stw637, 1511.06080; checked | D3 | Simulated bursty history and the same smoothed over 10³ yr, mean 0.1–0.3 M☉/yr; no onset mass (3.3) |
| Hosokawa et al. 2016 (OMK) | ApJ 824, 119, 10.3847/0004-637X/824/2/119, 1510.01407; checked | D3 | Simulated variable rates, 10⁻⁴–0.1 M☉/yr; onset ≳180 M☉ in one case; no matched pair (3.3) |
| Woods et al. 2021 (KEP) | ApJ 915, 110, 10.3847/1538-4357/abfaf9, 2102.08963; checked | D3 | Simulated histories, lifetime means 0.06–0.19 M☉/yr, compared with constant-rate models by final mass, not onset (3.3) |
| Nandal et al. 2023 (GEN) | A&A 677, A155, 10.1051/0004-6361/202346938, 2306.17223; title and authors match Crossref, no DOI on arXiv | D3 | Ten simulated histories from about 7.5 × 10⁻² M☉/yr; Appendix A compares accreting and non-accreting models at equal mass on the ZAMS (3.3) |
| Nandal et al. 2024a (GEN; "Nandal 2023" in 3.3–3.9) | A&A 685, A159, 10.1051/0004-6361/202345997, 2309.04435; authors match, title symbol differs, no DOI on arXiv | D3 | 3.6 |
| Hosokawa et al. 2013 (OMK; Yorke & Bodenheimer code) | ApJ 778, 178, 10.1088/0004-637X/778/2/178, 1308.4457; checked | D3 but for pulsation and detection | 3.8 |
| Haemmerlé et al. 2018a (GEN) | MNRAS 474, 2757, 10.1093/mnras/stx2919, 1705.09301; checked | D3 | 3.8 |
| Haemmerlé et al. 2019 (GEN) | A&A 632, L2, 10.1051/0004-6361/201936716, 1910.04776; checked | D3 but for the end of the discussion | 3.8 |
| Herrington et al. 2023 (MESA-HWW) | MNRAS 521, 463, 10.1093/mnras/stad572, 2208.00008; authors match, spelling of title differs | D3 | MESA r12778, 16 constant rates 10⁻³–1 M☉/yr, 20 M☉ seed, accreted entropy matched to the surface, extra surface pressure. Onset of CNO marks stable burning; no onset masses. Says the blue–red divide is 0.01–0.02 M☉/yr |
| Vorobyov et al. 2013; Matsukoba et al. 2021 | ApJ 768, 131, 10.1088/0004-637X/768/2/131, 1303.3622, checked; MNRAS 500, 4126, 10.1093/mnras/staa3462, 2011.02480, spelling of title differs | D2, with abstracts and conclusions | Disc calculations. The first takes the stellar radius from OP03 power laws, the second the luminosity from a HOY12 formula: no interior model |
| Ogata, Kan & Kamimura 2009 | PTP 122, 1055, 10.1143/PTP.122.1055, 0905.0007; checked, title symbol differs (an earlier version said no arXiv version was found) | D3 | Table I ratio to NACRE: 3.7 × 10²⁶ at 10⁷ K, 1.5 × 10⁶ at 10⁸ K, 95 at 1.5 × 10⁸ K, 1.0 from 2.5 × 10⁸ K. Notes that a stellar model with its rate conflicts with observed red giants |
| Nguyen et al. 2012 | PRL 109, 141101, 10.1103/PhysRevLett.109.141101, 1112.2136; title differs slightly | D3 | Three-body rate agrees with NACRE above 0.07 GK; says Ogata's deviates up to 0.11 GK |
| Ishikawa 2013 | PRC 87, 055804, 10.1103/PhysRevC.87.055804, 1305.0927; title symbols differ | D3 | Agrees with NACRE within a few percent above 10⁸ K, about 10 times it at 10⁷ K. Its own CDCC run reproduces Ogata's enhancement, which it attributes to missing rearrangement channels |
| Akahori et al. 2015 | PRC 92, 022801, 10.1103/PhysRevC.92.022801, 1401.4390; title differs | D3 | Rate close to NACRE, lower by up to a factor of six, attributed mostly to the width used; no low-temperature enhancement. Truncating its channels gives a spurious enhancement of 24 orders at 10⁷ K |
| Paulsen et al. 2025 | PRC 112, 015803, 10.1103/2h2s-sbyx, 2406.00397; title differs between arXiv and journal, 15 authors in both | D3 | New data: branching ratio 4.1(4) × 10⁻⁴, width 3.4(4) meV. Own reanalysis of Kibédi's 2014 data: 4.6(6) or 4.8(5) × 10⁻⁴ by two gating methods |

The audit missed Hosokawa & Omukai 2009b's 80% definition, Sharda 2025's and
Nandal 2025's fuel definitions, and Lee & Yoon 2016 as a MESA test at
4 × 10⁻³. The audit itself is not edited.

### 3.2 The 18 audit citation problems

| # | Result |
|---|---|
| 1 | Letter is ApJ 561, L55, 10.1086/324410; quotations not checked against it. Non-decisive |
| 2 | A&A 677, A155, 10.1051/0004-6361/202346938. 2.5 × 10⁻² M☉/yr seen in the paper's abstract |
| 3 | 557, A112 confirmed |
| 4 | A&A 489, 685, 10.1051/0004-6361:200809633 |
| 5 | Haemmerlé 2016 10.1051/0004-6361/201527202; 2021a 10.1051/0004-6361/202039686; 2024 10.1051/0004-6361/202450484; Saio 2024 10.1051/0004-6361/202449971; Marigo 2003 10.1051/0004-6361:20021756; Larkin 2023 10.3847/1538-3881/ac9b43 |
| 6 | Not rechecked. Non-decisive |
| 7 | MESA and a 0.2 M☉ seed, confirmed in the text |
| 8 | Eight authors; the MESA models take the simulated accretion history |
| 9 | 30 M☉ is the solar run MD3; the Z = 0 value is 50 M☉ (D2) |
| 10 | Both are in OP03: L_D is very small in the early low-rate episode, and at most about ¼ of L* at contraction |
| 11 | Different quantities: "∼50 M☉" is ZAMS arrival in the text for both rates, about 40 M☉ is S01's reading of the ¼-rate CN circle. The gap is at the edge of 20% and rests on a rounded number |
| 12 | Different statements: no significant burning above 0.1, not yet ignited by 10³ M☉ above 0.3 |
| 13, 14, 16, 17 | Not resolved. Non-decisive. For 14, quotations in this file come from the papers' own text |
| 15 | Checked 2026-11-24 (3.7): none found among the 335 papers citing OP03; the search is not a proof |
| 18 | Found on Crossref: Ezer & Cameron 1971, Cassisi & Castellani 1993, Palla & Stahler 1991 and 1992, Abel et al. 2002, Yoshida et al. 2006 and 2007, Ekström et al. 2012, Umeda et al. 2016, Schaerer 2002. Not checked: Palla & Stahler 1990, Bromm et al. 2001, Gao & Theuns 2007, the two reviews. Non-decisive |

### 3.3 Where each candidate stood (preliminary; scores in Part 4)

- **C1: scored in Part 4.** Before scoring it survived full reading only on the
  literal reading of its prior-study condition. Four points:
  - *Priors.* No paper read puts nuclear share, fuel use and ignition or joining
    on one accreting Z = 0 track and reports the masses. But papers from four
    lineages mark or state two epochs on one track: OMK (2003, 2006, 2012), NU
    (Ohkubo 2009), a fourth now dropped (amendment 12, Lee & Yoon), and GEN
    (Nandal 2024b Table 1). Not all of those epochs are onset criteria. If such
    a pair is enough to count as "already makes this comparison", C1 fails G1.
    It would not be single-source, as an earlier version of this entry said.
  - *One pair is published.* Nandal 2024b explicitly compares t_form = t_KH with
    joining; Hosokawa et al. 2010 uses the same estimate independently (solar).
    The pair cannot carry C1 as a new result on either reading.
  - *Could a pair differ by `U`?* Ignition against joining: no paper kept shows it
    (Lee & Yoon did, at 4 × 10⁻³, and is dropped by amendment 12). On the pair:
    OP03's 40 and ∼50 M☉ are marginal, and Hirano et al. 2014 (D2, 1308.4456)
    says ignition at ≃40 M☉ has "essentially reached" the ZAMS (on a track taken from HOY12,
    so not independent; see 3.6). Each group draws
    ignition at its own threshold. Share against fuel: an estimate only,
    ΔM/M = ΔX q f Ṁ / L with q = 6.4 × 10¹⁸ erg/g, convective fraction f 0.5–0.9
    and ΔX 7.5 × 10⁻⁴ to 10⁻³, gives 7–17% at 10⁻⁴ (20 M☉, 5.6 × 10⁴ L☉),
    7–27% at 10⁻³ (43–60 M☉, 3.5–5.6 × 10⁵ L☉) and 12–29% at 4 × 10⁻³ (100 M☉,
    1.3 × 10⁶ L☉). The 43 and 100 M☉ luminosities are assumed. Fuel burned before
    the share mark lowers these; fresh hydrogen mixed in raises them. The range
    straddles `U`: neither shown nor excluded. **Superseded at 1.1 × 10⁻³ by 3.4.**
  - *Fuel definitions exist* in two independent groups (Sharda 2025; Nandal 2025),
    though Nandal 2025's is applied after accretion and above 10³ M☉. Nandal 2023
    (2309.04435, 3.6) applies a fuel mark while accreting. Not found: a
    persistence window, a mixing test or negative controls.

  Joining masses at 10⁻³ are about 50 (OMK) and 60 M☉ (GENEC),
  on different codes and boundaries. Hosokawa & Omukai 2009b's ≃100 M☉ uses
  another criterion and a fitted, mass-dependent rate given as ≃10⁻³, so it is
  not comparable with these.
  The comparison below is kept as a record; Lee & Yoon is dropped by amendment 12.
  Under amendments 4, 5 and 7, ignition before joining is **not usable**. An
  earlier version called it usable because OP03 and Lee & Yoon share no author and
  use different codes; it had not compared their assumptions or cases.

  | | OP03 | Lee & Yoon 2016 |
  |---|---|---|
  | Surface | Spherical accretion shock and radiative precursor | Photospheric, cold disk accretion |
  | Start | 0.01 M☉, arbitrary entropy profile | 0.2 M☉, n = 1.5 polytrope |
  | Opacity | Tables at X = 0.72, Y = 0.28 (0.70 above 7000 K) | Not checked |
  | Where ignition and joining are compared | ¼ fiducial, 1.1 × 10⁻³: the paper gives ∼50 M☉ for joining and no ignition mass in its text; the variable rate ignites at about 90 and joins shortly after 95 | 4 × 10⁻³ only: ignites at about 65 and has not joined by 100 |
  | Ignition at ≤ 10⁻³ | See above | Not given; joins at about 30 |
  | Other stated assumptions | One dimension, hydrostatic core, constant rate apart from the variable case; disks, turbulence and magnetic fields neglected | One dimension, constant rate in these tracks, non-rotating structure with rotation as a post-process; hydrostatic treatment not checked |

  The papers show the ordering in different regimes. Lee & Yoon's 4 × 10⁻³ track
  fails to join because radiation pressure impedes contraction, and their own paper
  argues that rotation changes this limit, so at least 35 M☉ measures a failure to
  join rather than a delay. OP03 says that when hydrogen burning becomes significant
  contraction halts and the star relaxes quickly to the ZAMS. The 40
  M☉ quoted for OP03's ignition is not in the paper's text. It is the project's own
  S01 reading of the CN marker in OP03 Fig. 1 (audit problem 11), and the marker has
  no stated threshold.
  Hirano et al. 2014 disagrees but shares an author with OP03. Nandal 2024b
  Table 1 is one group's and too early to be decisive. The two fuel definitions
  (Sharda 2025; Nandal 2025) share no author but are linked (3.5); they are usable
  as definitions only.
  No pair is now shown to differ by `U`: the one paper that showed it is dropped, and
  3.4 gives no support for share against fuel at 1.1 × 10⁻³.
- **C2: fails G3 on present reading.** Three recent measurements agree with the
  older adopted rate; even +34% shifts T_c by about 0.6% (estimate: exponents
  41 for 3-alpha and 10.3 for p + ¹⁴N at 10⁸ K), far below `U`.
  The +34% value is one 2020 measurement. Luo et al. 2024 contradicts it with
  different authors; Paulsen et al. 2025 does too but shares authors with it.
  It is six years old, under the ten-year limit (amendment 9), so it counts as too
  early rather than unsupported. This does not change C2: even +34% shifts T_c by
  about 0.6%.
  **C2 reading, 2026-11-24** (0911.2420 stellar section, 2009.10915, 2310.18475, 2311.08781
  read for method and results, and their conclusions and 0911.2420's discussion in the review; 2007.15374 and 2406.00397 read in full, later the same day;
  the numbers are from the texts). Kibédi 2020
  5.1(6) meV is contradicted by Luo 2024 (4.0 ± 0.3 ± 0.16 × 10⁻⁴) and Rana 2024
  (3.75(40) meV; two methods, 4.01(30) and 4.04(30) × 10⁻⁴), which share no author with it
  or with Paulsen 2025 (full lists compared by surname). Paulsen 2025 shares eight authors
  with Kibédi 2020 (8 of its 15, 8 of Kibédi's 20: the shares differ, so the case is named), and it reanalyses the same 2014 data; it names three problems in
  that analysis (efficiencies relative rather than absolute, the number of detector pairs
  reported as half its value, and an energy gate that takes in events the efficiency does not
  count), tests its method on ²⁸Si, where it recovers 0.98(4) for a known 1.0, and excludes an
  Efimov state as the cause. Eriksen 2020 shares five authors with Kibédi (most names differ, amendment 9) and one surname with
  Rana (K. Banerjee, listed at the same Kolkata centre in both, so probably one person). It
  measures another quantity, the E0 branching, so the link does not touch the branching
  ratio. Kibédi's own 5.1(6) meV uses Eriksen's E0 value.
  *The ratio and the width are different claims.* Luo, Rana and Paulsen support the adopted
  ratio. Rana's 3.75(40) meV uses the older E0 value, 6.7(6) × 10⁻⁶, stated in its text; with
  Eriksen's 7.6 Rana's text gives 3.30(26) meV (called the executor's arithmetic here before),
  near Paulsen's 3.4(4). Eriksen's lower width therefore rests on one E0 remeasurement, four older values
  averaged with it, and is not independently repeated in what was read; it is recorded, not used. In Ekström 2010's static models a rate change far larger than any of
  these shifts CNO ignition in T_c at 15 M☉; its 60 M☉ models are sustained by CNO from
  the ZAMS and their tracks only shift. No accreting track varies the rate in what was read.
  The T_c estimate was recomputed: exponents 41 and 10.3 at 10⁸ K, summed, give −0.57% for
  +34% and +0.23% for −11%. To move onset mass by 20% with −0.57%, T_c would have to rise more
  slowly than M^0.03 near onset. That slope was not measured on a track here, so the step to
  onset mass stays an estimate.
  *Low-temperature calculations* (seed list; not in the reading above). Ogata 2009 finds 26
  orders of magnitude more than NACRE at 10⁷ K, 1.5 × 10⁶ times it at 10⁸ K and 95 times at
  1.5 × 10⁸ K (Table I; Nguyen 2012 puts the deviation up to 0.11 GK). That covers onset
  temperatures and at 10⁸ K exceeds the factor near 10⁴ that `U` needs. Nguyen 2012, Ishikawa 2013 and Akahori 2015 share no author
  with it or each other and find no large enhancement above about 0.07 GK. Ogata is one group, older than
  ten years and contradicted, so it is not used. Ishikawa and Akahori each reproduce the
  enhancement with a truncated calculation and explain it as an artefact; Nguyen says Ogata's
  α–α interaction does not reproduce the phase shifts. (Until the review Ogata's paper had not
  been read and its 10⁸ K ratio was recorded as unread.) The largest difference near 10⁸ K among the other three is Akahori's, up to a factor of six; that
  shifts T_c by 3.6% on the same exponents, so onset by at most 3.6% if T_c rises at least as fast as M.
- **C3: fails G2** by the no-hot-boundary default.
- **C4: reopened** (scored in Part 4). An earlier version said it fails on either
  reading. Smith et al. 2012 is a matched-mass test of the radius to 20 M☉ and
  does not reach burning, so it does not test onset mass. Nandal 2023 (2309.04435, 3.6) compares a smooth variable history with
  a constant rate at the same final mass; no bursty matched-mass test of onset was
  found.
  **C4 reading, 2026-11-24.** Sakurai 2015 (1505.03954, read in full): four burst
  patterns against a constant rate at the same mean, 0.1 M☉/yr, 2 M☉ seed, η = 0.1 (0.01 in one),
  OMK authors. Quiet phases of ≳10³ yr let the star contract at early times, and later the
  evolution is almost that of the constant rate. Rate outside C4's 10⁻³–10⁻², and no
  onset mass is stated (a hydrogen-burning core is drawn in Fig. 5). It says η matters little
  beyond about 100 M☉, which is where onset lies at C4's rates. Hosokawa 2016
  (1510.01407): full reading below. Vorobyov 2013 (1303.3622) and Matsukoba 2021
  (2011.02480) are disc calculations with no interior model (3.1).
  *Sakurai 2016* (1511.06080, read in full; OMK-linked authors): a disc simulation gives a bursty
  history to 1.6 × 10⁴ M☉ at mean 0.1–0.3 M☉/yr, run through STELLAR raw and smoothed over
  10³ yr. Seed a 2 M☉ n = 1.5 polytrope, η = 0.1, disc only beyond about 1,000 M☉. The text says
  the radius follows the constant-rate one; it does not discuss the smoothed run, and gives no
  burning onset. Its reason is that quiet phases are shorter than 10³ yr; it says the
  ordinary Pop III case (Vorobyov 2013) has quiet phases of 10³ yr and more, so by the executor's reading
  this result does not carry over to C4's range.
  *Hosokawa 2016* (1510.01407, read in full with its appendix, references excluded; OMK authors): five
  minihaloes; STELLAR fed the simulated rate averaged over 300 yr (30 yr at higher
  resolution), 1 M☉ n = 1.5 polytrope start, η = 0.01. Rates vary from 10⁻⁴ to 0.1 M☉/yr in the
  resolution tests. In case B contraction starts near 30 M☉, is interrupted near 45, and
  hydrogen burns in the centre at ≳180 M☉; burning means a depletion time shorter than the
  main-sequence life at that mass. The 2D runs of the same clouds have smoothly evolving rates
  but other masses and times, doubling the resolution changes the rate history and the final
  mass by about 10%, and the no-feedback runs change the supply. None holds delivered mass or
  mean rate fixed, so none is a matched test, and no 2D onset mass is given. Its own
  resolution tests do not converge. *Its appendix is the nearest to a prior test found:* one
  idealized cloud run in 2D (smooth) and 3D (strongly fluctuating, also at double resolution and
  with a smaller sink). The text calls the evolution "comparable", the 3D star contracting to
  the ZAMS at a "relatively low" mean rate with no bloating, ending at 60–70 M☉. The rate is not
  stated in the text, delivered mass is not matched, and no burning onset is given, so it does
  not meet C4's "controlled matched-mass test". It points to a small effect when bursts stay
  below the bloating rate, which counts against C4's G3 at the low end; Smith 2012
  shares two of its five authors with this paper, so most names differ (amendment 9), but it
  tests the radius, not onset.
  *Woods 2021* (2102.08963, read in full but for its introduction; KEPLER, 10 M☉ n = 3 polytropes): rates from eight
  simulated haloes at 10 kyr sampling. Final masses are within about 10% of those interpolated
  from constant-rate models at the lifetime mean rate. Means are 0.06–0.19 M☉/yr and no onset
  mass is given. Its companion (Woods et al. 2024, 2112.09142, D2) has no matched run.
  *Nandal 2306.17223* (read in full; GENEC, cold, 2 M☉ seed): rates start near 7.5 × 10⁻² M☉/yr
  and vary over six orders of magnitude; nine of ten models stop accreting before hydrogen
  burns. Its Appendix A puts a 491 M☉ accreting model and a non-accreting one of the same mass
  in the same place on the HR diagram (also at 932 M☉) and says history has "near negligible
  impact" on core hydrogen burning. The mass is fixed, so this cannot test onset mass.
  *2309.04435 against C4:* its two histories end at the same mass (917 M☉) but reach the ZAMS at
  120 and 34 M☉, because their rates differ before then. So onset mass is not set by final mass, and
  a C4 pair must match delivered mass over the time before onset, not only at the end.
  *Toyouchi 2023* (2206.14459, D2) says it follows stellar evolution under variable accretion,
  but it uses fitted radii for two states. *Forward citations* of eight C4 papers (587 citing
  papers, 2026-11-24): keyword flags gave 23; abstracts of six were read and two papers
  opened (Toyouchi 2023, Woods et al. 2024); 12 have no abstract. No matched-mass
  onset test was found.
  No bursty matched-mass onset
  test at 10⁻³–10⁻² M☉/yr was found; this is not proof of absence.
  That the radius effect depends on the boundary is calculated by Smith et al.
  alone, by switching boundary mid-run. An earlier version called it usable with
  Lee & Yoon, which is dropped (amendment 12). For onset mass it is not shown.
- **C5: fails G2** while the M13→M14 bridge is unresolved.

C3 and C5 fail G2 by rule. Failing G2 alone does not settle a candidate: one that
passes G1 and G3 and fails G2 for a bounded cause gives a rescope (1.10). Earlier
text saying that only C1 could change the outcome was wrong. C1, C3 and C4 could.
C3's hot boundary: no stock control for it was found by keyword in MESA r26.04.1's
`controls.defaults` (checked 2026-11-24), though the `other_surface_pt` and
`other_accreting_state` hooks exist, so whether the cause is bounded is open. The ADS check is done (3.7). The step 3 screen and
readings that replaced amendment 3's last steps (amendment 9) are in 3.6 and 3.8, with the
papers left partly read accepted by amendment 17. "Already makes this comparison" is read
strictly (amendment 10). Scores are in Part 4.

### 3.4 Share against fuel in the S05 pilot (amendment 6, 2026-11-24)

Saved histories at 1.1025 × 10⁻³ M☉/yr; no solver run. Method frozen in commit
`2170c7a` before the values were read. Script and output are outside the
repository in `~/.local/share/renaissance-s07/pilot/` (script SHA-256 `2d34b9804fce524a…`).
Masses in M☉.

| Run | 80% hydrogen power | L_nuc = L_intr | 0.1% of H used | ΔX = 10⁻³ | Four shifts |
|---|---|---|---|---|---|
| baseline | 42.50 | 42.91 | 42.92 | 44.03 | 0.0–3.6% |
| finer mesh | 42.49 | 42.92 | 42.93 | 44.00 | 0.0–3.5% |
| 10 yr timestep cap | 42.49 | 42.89 | 42.94 | 44.03 | 0.1–3.6% |
| 5 yr timestep cap | 42.47 | 42.88 | 42.95 | 44.06 | 0.2–3.8% |

- All four shifts are under 15% in every run, so by the frozen rule **share
  against fuel gives no support to G3 at this rate**. `yx_energy` uses identical
  inputs and reproduces the baseline.
- The executor's earlier figures were wrong. The 7–29% assumed a convective
  fraction of 0.5–0.9 (here 0.16–0.33 at these marks) and no earlier burning; the
  11–15% assumed a steady fall after the share mark. In fact 86–87% of the 0.1%
  is already used when power reaches 80%, by burning during contraction.
- CNO overtakes pp at 41.37–41.51 across these runs in the S05 report. The fuel
  marks follow it by 3.4–6.5%, several times the numerical spread of either. The report's 43.08 for L_nuc = L_intr is the
  first saved row at or above 1.0; 42.91 is interpolated.
- Central hydrogen is not strictly monotone. Below 45 M☉ the rises are at most
  9 × 10⁻⁵ each. Above 45 M☉ the capped-timestep runs rise 62 and 140 times, by at
  most 1.1 × 10⁻⁴ each but 1.2 × 10⁻³ and 3.0 × 10⁻³ in total; the other two do
  not. The cause was not studied. The four marks come earlier, and in every run
  the first crossing and the one that stays are the same row.
- One code, rate, boundary and mixing choice; development data, not blind and not
  scored. Nothing follows for other rates. Numerical convergence is not claimed.
- The specification makes a fuel-budget onset that matches CN takeover within
  uncertainty a methods note. This reading does not settle that: the 3.4–6.5%
  offset exceeds the numerical spread, and the physical uncertainty is unknown.
- What could still carry C1 is ignition against joining, not yet usable (3.3), or
  another accretion rate.

### 3.5 Ties and citations (amendment 8, 2026-11-24)

OpenAlex, looked up by DOI after amendment 8 was committed (`e790a9d`). Percentile is
its normalised rank; counts include self-citations, which were not removed.
Output: `~/.local/share/renaissance-s07/search/percentile.json`. Not run for Hosokawa
& Omukai 2009a, Hirano et al. 2014, Nandal 2025's companions or Rana et al. 2024.

| Paper | Year | Citations | Percentile | By the default |
|---|---|---|---|---|
| Yoshida et al. 2006 | 2006 | 573 | 99.6 | Widely referenced |
| OP03 | 2003 | 390 | 98.1 | Widely referenced |
| Hosokawa et al. 2010 | 2010 | 279 | 95.2 | Widely referenced |
| HOY12 | 2012 | 216 | 95.0 | Widely referenced |
| Ohkubo et al. 2009 | 2009 | 140 | 89.5 | Just below |
| Nandal 2024b | 2024 | 27 | 88.9 | Just below |
| Smith et al. 2012 | 2012 | 58 | 88.6 | Just below |
| Hosokawa & Omukai 2009b | 2009 | 58 | 63.2 | No |
| Lee & Yoon 2016 (dropped, amendment 12) | 2016 | 20 | 62.1 | No |
| Sharda 2025; Nandal 2025; Paulsen 2025 | 2025 | 22; 13; 6 | 93.9; 87.2; 67.0 | Too early |
| Kibédi 2020; Luo 2024 | 2020; 2024 | 50; 6 | 89.0; 64.3 | Just below; no |

- **What OP03 is cited for.** Among the 49 papers held, 20 cite it. The contexts found
  concern the contraction picture, the critical rate near 4 × 10⁻³ and CN support, not
  a gap between ignition and joining, so its standing does not transfer to that gap.
  Those 49 were chosen for this topic and many share authors with OP03. Other uses were
  not searched.
- **Lee & Yoon** is cited by 3 of the 49; the one context matched concerns envelope
  inflation and rotation, not ignition or joining. Neither route supports their 65 M☉.
- **Ties.** Sharda 2025 and Nandal 2025 share no author, but Haemmerlé (Sharda) wrote
  Haemmerlé et al. 2018a with Woods and Whalen (Nandal 2025), and Nandal 2024b thanks
  Haemmerlé. They are recorded as linked. They stay usable only as two statements of a
  definition, not as support for a physical result. No supervisor-student tie was
  established for any pair; the papers rarely say, and other pairs were not checked.

### 3.6 Step 3 screen (amendment 9, 2026-11-24; readings in 3.8)

Titles and abstracts of the 1,241 hits, used only to find papers. A keyword filter
flagged 249; a test on 20 known papers found it misses some (Hosokawa & Omukai
2009a among them, and OP03, a seed, is not in the pool), so a broader filter was
added: 440 hits, 275 new. Abstracts of about 50 were read to sort them. By title and
abstract the papers to read in full and not yet held are:

- at or near C1's rates: 1008.4262, 1210.3035, 2309.04435, 1408.2082 (dark-matter
  powered, accreting, MESA);
- much higher rates (supermassive stars): 1302.6065, 1609.04457, 1611.09601,
  1703.07480, 1711.09916, 1910.04776, 2303.12100, 10.1051/0004-6361/202039686;
- to check for a zero-metal accreting model: 2004.14857, 0910.4398, 1807.06355.

41 hits have no abstract and were judged by title. The lists are in
`~/.local/share/renaissance-s07/search/` (`step3_flag.json`, `step3_extra.json`).
Some on the list may not qualify.

**First reading, 2309.04435 (Nandal et al. 2023, GENEC), onset passages only; the
rest of the paper is still to be read.** Assumes cold thin-disk accretion (accreted
entropy equals the surface's), a 2 M☉ fully convective seed, and a prescribed rate.

- At 10⁻³ M☉/yr, core hydrogen burning starts (10⁻³ of the central fuel burned) at
  62.8 M☉, and the text elsewhere has the Z = 0 model reaching the ZAMS at 63 M☉. The
  paper does not say how the second was read. Fuel mark and joining agree to 0.3%.
- A variable history (Yoshida 2007) and a constant 2.62 × 10⁻⁴ M☉/yr, both ending at
  917 M☉, reach the ZAMS at 120 and 34 M☉. Onset mass depends on history there, but
  the histories differ in rate at that time and neither is bursty. One group.

Hirano et al. 2014's "≃40 M☉ ... essentially reached" describes a track it takes
from HOY12, so it is not an independent calculation. It is used above only as OMK's.

### 3.7 SciXplorer forward citations (2026-11-24)

Script `~/.local/share/renaissance-s07/search/scix.py`; results `ads.json`. The token
is outside the repository, sent only to `scixplorer.org`, with redirects refused.

| Paper | Citing papers fetched | Not in the 1,241 pool |
|---|---|---|
| OP03 | 335 | 48 |
| Hosokawa & Omukai 2009a | 403 | 78 |
| HOY12 | 194 | 3 |

- 126 papers were new. All titles were read; none appears to compute an accreting
  zero-metal stellar interior. Most are reviews, proceedings or massive-star papers.
- A full-text query among the 335 (an accreting star with a stellar-evolution code or
  structure equations, and zero metal) gave 44. The relevant ones shown were already
  held or on the 3.6 list, except Iocco 2008 and the non-accreting Bahena 2010.
- Audit problem 15 asks whether a non-OMK code has reproduced OP03's 4.41 × 10⁻³ run.
  None was found. Lee & Yoon 2016 (dropped as evidence, amendment 12) is nearest: MESA
  at 4 × 10⁻³, cold boundary, using OP03's own data for the 4.4 × 10⁻³ shock case. Full-text search can miss
  papers, and the 44 were not all read.
- With OP03 accepted (amendment 11), its text counts for C1 as follows: below the
  critical rate, contraction halts when hydrogen burning becomes significant and the
  star "relaxes quickly to the ZAMS"; in the variable-rate case it ignites at about 90
  and relaxes to the ZAMS shortly after 95 M☉, some 6%. Neither shows a gap of `U`.
  Its critical rate near 4 × 10⁻³ and the CN-supported ZAMS are accepted.
- This lowers the risk that a decisive paper is missing. It does not add support for
  C1's gap, and it does not replace the step 3 reading.

### 3.8 Step 3 readings (2026-11-24)

Depth: **full text** 1210.3035 and 2309.04435; **relevant sections** 1008.4262 (Sections
1, 2.1 start, 4, 6 and the Fig. B17 caption), 1609.04457 (method, results, discussion),
1910.04776 (method, results and tables, start of discussion), 1807.06355 (all but its
opening and closing pages), 1302.6065 (Sections 1–3.0 and the low-rate parts), 1703.07480 (method, results,
conclusion); **abstract, conclusion and onset passages only** 1611.09601, 1711.09916,
2303.12100, 0910.4398, 2010.08229, 2004.14857. Amendment 9 asks for full readings, so the
last group does not satisfy it and the section readings satisfy it only in part.

| Paper (lineage) | Bears on C1 |
|---|---|
| 1210.3035 (OMK) | Structure calculation coupled to 2D radiation hydrodynamics, rate set by the simulation; KH start and ZAMS arrival marked, no burning mark; ZAMS at 16.6 M☉, when accretion ends |
| 1008.4262 (OMK, spherical, hydrostatic, steady accretion) | Marks hydrogen power over 80% of surface luminosity, called the main-sequence arrival. At Z = 0 the track reaches the Eddington limit near 80 M☉; no joining mass and no second mark |
| 1408.2082 (MESA, dark-matter powered) | No fusion included: out of scope |
| 2309.04435 (GENEC) | Full text adds to 3.6: with the Yoshida 2007 rate, it says its own track and Ohkubo et al. 2009's both end the pre-main sequence and begin core burning at about 120 M☉, with different seeds and codes. Comparison made by Nandal et al. from Ohkubo's published data |
| 1302.6065 (OMK, stability analysis of HOY12 tracks; no new track) | At 10⁻³ "nuclear ignition" and reaching the ZAMS are the same point: ≃50 M☉ |
| 1807.06355 (OMK review of HOY12) | Same track: burning starts "just after" 30 M☉; the radius then follows the ZAMS relation |
| 1910.04776 (GENEC, cold, 1–1000 M☉/yr) | H-burning starts at 5 × 10³ to 10⁵ M☉; no ZAMS contraction: the star follows the Hayashi limit |
| 1609.04457 (NU-type code, cold, 0.1–10 M☉/yr, 10 M☉ seed) | Core contracts until CNO burning "starts to sustain the star" at log T_c ≃ 8.2, at higher mass for higher rate; no ZAMS arrival. Authors overlap OMK |

- **A fifth account** (Sakurai 2015, OMK authors, Yorke & Bodenheimer code): at 10⁻³ hydrogen
  burning begins at about 40 M☉, "after this point" the radius traces the ZAMS relation.
- **One track, four accounts.** HOY12's 10⁻³ track: HOY12 says burning "finally begins"
  and the radius follows the ZAMS for ≳50 M☉; Hirano et al. 2014 has burning start at ≃40;
  Inayoshi et al. 2013 (1302.6065) ignition at ≃50; the 2019 chapter just after 30. All
  overlap in authors with HOY12 (amendment 9), no number has a stated threshold and the
  figures were not re-read. This shows how loosely onset is reported. It is not a
  measured disagreement of `U`, and it is not evidence for or against C1.
- **Coincidence in the calculations that place both on one accreting Z = 0 track:**
  Nandal 2023 62.8 and 63 M☉ at 10⁻³; OP03's variable case about 90 and after 95; the
  OMK papers above treat the two as one point. With Lee & Yoon dropped (amendment 12),
  no paper read shows a gap above `U` at about 10⁻³ (for 1 M☉/yr see below).
- The published numbers are mostly rounded, so a difference of 10–20% could hide in them.

**The seven papers first searched only by keyword** (stated conclusions):

| Paper | Conclusion | Bears on C1 |
|---|---|---|
| 1703.07480 Woods 2017 (KEPLER, cold, 10 M☉ seed, 0.01–10 M☉/yr) | Relativistic instability ends the star at 1.5–3.3 × 10⁵ M☉ for 0.1–10 M☉/yr; at ≤10^−1.5 the star exhausts hydrogen first. 1 M☉/yr: 10⁸ K at about 1,485 yr, convective core at about 2,000 yr. Says its difference from Umeda 2016 at 10 M☉/yr is unexplained | No ZAMS mass or second mark in the text read; lowest rate 0.01 |
| 1711.09916 Haemmerlé 2018 (GENEC, rotation) | Supermassive stars must rotate slowly; accreted angular momentum about 1% of Keplerian. Burning halts core contraction at 2–3 × 10⁴ M☉; the surface cannot contract to the ZAMS | No joining |
| 2010.08229 Haemmerlé 2020 (analysis of GENEC models) | Final mass at most 5 × 10⁵ M☉ in atomically cooled haloes; burning start seen as a knee near log M = 4.3 at 10 M☉/yr | No joining |
| 1611.09601 Nakauchi 2017 | Steady winds do not stop growth of swollen protostars | No onset |
| 2303.12100 Kimura 2023 (3D, about 10 yr, to 10 M☉) | Swollen star forms as 1D models predict; turbulent case rotates fast | Ends before burning |
| 0910.4398 Begelman 2010 (analytic) | Convective core in an envelope holding most of the mass; burning confined to the core | No onset mass; not a track |
| 2004.14857 Tognelli 2020 (0.7–0.8 M☉, Z ≥ 10⁻⁴) | Lithium depletion needs cold accretion from a small seed; hot accretion models match standard ones | Not Z = 0, not massive |

- Woods 2017, 1711.09916 and Haemmerlé 2018a (1705.09301) have the same five authors, so
  Woods is a separate code but not an independent group (amendment 9).
- **A gap above `U` on one track, at 1 M☉/yr** (1711.09916; cold boundary, 10 M☉ seed,
  structure stated to be identical to Haemmerlé 2018a): burning "becomes efficient,
  triggering convection" at about 3,000 M☉, and "efficient enough to halt contraction in
  the convective core" at 20,000–30,000 M☉, a factor of 7–10. Table 2 of 1910.04776 has
  burning beginning at 5,000 M☉ at this rate; the 2019 chapter about 4,000; Woods 2017
  10⁸ K at 1,485 yr. Limits: one group, no stated threshold for either mark, values read
  from prose, neither mark is joining, rate about 10³ times the pilot's (C1's gate text names no rate), seen after the drop
  of Lee & Yoon. By amendment 10 it keeps the question open and is not evidence.
- None of the other six places two onset marks on one accreting Z = 0 track, and none
  of the seven does so near 10⁻³ M☉/yr.

**Fast-growth reading (amendments 15 and 16).** Haemmerlé 2018a: read in full at the
review (method, 3.1–3.2 and most of 4.3 before). Umeda 2016: method, results, captions, table. Hosokawa 2013 (1308.4457): later read in full (amendment 17) except the pulsation
and detection sections, so method, interior and surface results, η tests, conclusion.

| Paper, boundary, seed | Marks stated in text |
|---|---|
| Haemmerlé 2018a (GENEC), cold, 10 M☉ seed (2 M☉ at ≤0.01) | 10⁻³: convective core at 40 M☉ with T_c locked at 1.26 × 10⁸ K, smallest radius at 50 M☉. ≥0.1: 3-alpha then CNO, convective core, T_c locked; no mass in text. Its 0.01 track oscillates, reaching the Hayashi limit at 600 M☉ (outer 0.1% without energy generation) or staying blue near 70,000 K (outer 1%), so the outer-layer treatment decides it and the text puts the critical rate nearer 5 × 10⁻³ than 5 × 10⁻². Says high rates onto low-mass cores make convergence difficult |
| Hosokawa 2013 (Yorke & Bodenheimer code), 2 M☉ seed, η = 0.1 unless stated (0 to 1 tested) | 1 M☉/yr: burning begins at about 4,000 M☉, after which T_c is fixed, and "ignition … halts the KH contraction within and near the convective core". 0.1: before 1,000 M☉. Burning core defined by hydrogen depletion time shorter than the main-sequence life at the same mass |
| Umeda 2016, cold, 10 M☉ seed | Core contracts until CNO burning starts to sustain the star at log T_c ≃ 8.2; no second mark |

- **Seeds.** Hosokawa 2013 starts from 2 M☉ at 0.01–1 M☉/yr; Umeda 2016, Woods 2017 and
  Haemmerlé 2018a (≥0.1) start from 10 M☉. An earlier reply said every group stating a
  seed used 10 M☉; that was wrong. A 1 M☉
  seed at a constant fast rate is untested in what was read. Hosokawa 2016 (3.3, C4) starts from
  1 M☉ with a variable rate that bursts above 10⁻² M☉/yr, so the seed is not untried under fast growth.
- **Full reading of 1711.09916** confirms the two marks and adds no threshold; the 3,000
  M☉ statement is when the seed's layers have contracted and T_c passes 10⁸ K, and the
  20,000–30,000 M☉ one is the end of the centre's spin-up. Structure stated identical to
  Haemmerlé 2018a.
- **Against a gap at 1 M☉/yr.** Hosokawa 2013 makes burning start and contraction halt one
  point, where 1711.09916 has 3,000 and 20,000–30,000 M☉. The groups share no author.
  η = 0 differs below about 100 M☉ and looks like η = 0.1 above 10³ M☉ (Hosokawa 2013). The two do not say the same thing about core and star, so this is a disagreement in
  description, not a measurement of either.
- **At 10⁻³, convective core 40 and smallest radius 50 M☉** (Haemmerlé 2018a, rounded):
  20% of 50 or 25% of 40. The earlier statement that no paper shows a gap near 20% at
  about 10⁻³ was wrong as worded. One mark is the radius minimum, which the gate does
  not let carry C1 alone, and Nandal 2023 (same code family) puts its fuel mark and joining at 62.8
  and 63 M☉, so it is recorded and not counted.
- **The share of luminosity is the open point at fast rates.** Hosokawa 2013 says
  contraction of the envelope still supplies most of the surface luminosity after
  ignition (its passage concerns ≳10⁴ M☉), with nuclear heat kept in the core. A mark that
  compares nuclear power with surface light could then differ from a mark on burning or
  fuel. No masses are given, and "nuclear share" can mean heat made or heat escaping.
  **Correction:** an earlier version counted Haemmerlé 2019 as later, independent support.
  Its sentence that the surface is powered by envelope contraction, not burning, closes a
  passage on one model at 1,000 M☉/yr and solar metallicity, outside C1. Haemmerlé 2018a, at
  Z = 0, plots total and hydrogen luminosity (Fig. 3) and says of 10⁻³ M☉/yr that CNO becomes
  the dominant source; its curves at fast rates were not digitized. So the 2013 statement has
  no independent support and is older than ten years: unsupported, not used.

C1 is scored in Part 4.

### 3.9 Where the citing papers come from (2026-11-24)

Asked by Peter. SciXplorer, first author's affiliation, country by keyword (approximate;
'unknown' has no readable country). A citing paper that shares any author with the cited
one is counted as shared and not in the last columns. Script
`~/.local/share/renaissance-s07/search/country.py`.

| Paper | Citing | Share an author | Outside Japan, no shared author | Japan, no shared author | Unknown |
|---|---|---|---|---|---|
| OP03 | 335 | 62 | 180 | 47 | 46 |
| Hosokawa & Omukai 2009a | 403 | 42 | 274 | 40 | 47 |
| HOY12 | 194 | 40 | 118 | 20 | 16 |
| Umeda 2016 | 125 | 29 | 73 | 5 | 18 |
| Hosokawa 2019 chapter | 3 | 0 | 3 | 0 | 0 |
| Inayoshi 2013 | 47 | 23 | 20 | 1 | 3 |
| Haemmerlé 2019 | 35 | 18 | 12 | 1 | 4 |
| Nandal 2023 | 19 | 12 | 6 | 0 | 1 |
| Ohkubo 2009 | 113 | 37 | 56 | 10 | 10 |

- Of the four papers last read, three are from Japan; Haemmerlé 2019 is from Switzerland
  and Germany, with Canada and China.
- Citation is not a test of the result. Calculations by groups outside Japan that bear on
  the points: at 10⁻³, Nandal 2023 (GENEC, Switzerland and Belgium) for ignition and joining
  (62.8 and 63 M☉); at high rates, Haemmerlé 2018a and 2019 (GENEC) for the star staying
  swollen and not joining; Woods 2017 (KEPLER; same five authors as Haemmerlé 2018a) gives no joining mass; Herrington 2023 (MESA)
  as held. None outside Japan and the GENEC group was found that places ignition and joining
  on one accreting Z = 0 track at about 10⁻³.
- How citing papers use each result was not read.

## Part 4. Scores and decision (2026-11-24)

Applied to Parts 1–3 under amendment 18. No solver was run and no track is scored
against `U`. Two executor defaults enter: 20 runs per candidate and no hot boundary.

### 4.1 Decision

**Go, on C4 alone.** It is a narrow go. C4 passes G3 because its frozen rule asks only
that an effect of `U` is *not already excluded* by a corroborated result. Nothing read
shows that the effect is that large, and the nearest evidence points to a small one
below the bloating rate. A null is a likely outcome, and the specification calls it a
short note.

| Candidate | G1 new | G2 measurable | G3 interesting | Result and deciding rule |
|---|---|---|---|---|
| C1 criteria and fuel budget | Pass: no paper read makes the same comparison with masses (strict reading, amendment 10); search limits in 4.4 | Pass as an estimate at about 10⁻³–4 × 10⁻³ M☉/yr. Fail at 0.01–1: S06, S02 and S03 specify no such rates, and a 1 M☉ seed at a constant fast rate is untried in what was read (MESA ran them from 2 and 20 M☉, 4.5) | **Not passed** on usable evidence at any rate (4.2) | Not go. 1.9 G3; amendments 4, 9, 10 |
| C2 3-alpha rate | Pass: no accreting track with a varied rate found; Ekström 2010 is static | Pass: `special_rate_factor` is documented in MESA r26.04.1 (`star_job.defaults`) | **Fail:** +34% gives −0.57% in T_c, a factor of six gives 3.6%; `U` needs a factor near 10⁴ (1.2^51.3) if T_c rises at least as fast as M. No published onset bound exists to improve. Estimate, inputs in 3.3. **The result rests on not using Ogata 2009**, whose rate at 10⁸ K (1.5 × 10⁶ times NACRE) exceeds that factor (4.5) | Not go. 1.9 G3 |
| C3 critical rate, shock boundary | No independent shock-retaining test found (3.7) | **Fail** by 1.2, no hot boundary | Not needed | Not go. 1.2, 1.9 G2 |
| C4 bursty and smooth, matched mass | Pass: no controlled matched-mass onset test at 10⁻³–10⁻² found | Pass, with conditions (4.3) | Pass: not excluded by a corroborated result | **Go.** 1.9, 1.10 |
| C5 onset and supply end | Not needed | **Fail** while the M13→M14 bridge is unresolved | Not needed | Not go. 1.9 G2 |

Because one candidate is go, rescope is not reached (1.10). C1's and C3's bounded causes
are recorded and no change is proposed for them.

### 4.2 C1, G3 by rate

| Rate (M☉/yr) | Pair | Evidence | Usable for `U`? |
|---|---|---|---|
| 1.1 × 10⁻³ | Share and fuel | Pilot 0.0–3.8%, development data (3.4) | No support |
| 10⁻³ | Ignition and joining | 62.8 and 63 (Nandal 2024a); OMK accounts treat them as one point | No support |
| 4 × 10⁻³ | Share and fuel | Estimate 12–29% with assumed luminosities. The same method gave 7–27% at 10⁻³, where the pilot found at most 3.8% | Uncertain: keeps the question, not evidence (amendment 10) |
| 0.01–1 | Share and fuel or burning | Hosokawa 2013, and HOY12 by the same group: contraction still powers the surface after ignition. Older than ten years, no independent support after the 3.8 correction | Unsupported (amendments 4, 9) |
| 1 | Burning efficient and contraction halted | 3,000 and 20,000–30,000 (1711.09916, one group); Hosokawa 2013 makes them one point | Single group and disputed |

Each definition is used by two groups: share by Hosokawa & Omukai 2009b and Ohkubo 2009
(no shared author), fuel by Sharda 2025 and Nandal 2025 (no shared author, tie noted in
3.5). What is missing is usable evidence that they differ by `U`. A reader who takes "could
differ" to include the 4 × 10⁻³ estimate would pass C1 there. The lane result would still be
go, with C1 added.

### 4.3 C4, the studies that decide it

n/s: not found in the text. "Fuel" is whether a central hydrogen budget is reported apart
from accretion power. Citations and depth are in 3.1.

| Study (lineage, solver) | Question | Rate and history (M☉/yr) | Boundary, seed | Onset mark | Fuel | Composition | Why not C4's test |
|---|---|---|---|---|---|---|---|
| Smith 2012 (OMK) | Variable rates and radius | Simulated and its mean, 2.4 × 10⁻³ and 10⁻³ | Hot; cold from 2.5 M☉ in Fig. 6 | None reached | No | n/s | Ends at 20 M☉, before burning |
| Sakurai 2015 (OMK, Yorke & Bodenheimer) | Bursts and bloating | Four patterns, 1 and 10⁻³, against constant 0.1 | η 0.1 (0.01 in one); 2 M☉ | None stated for these runs | No | X 0.72, Y 0.28 | Rate; no onset mass |
| Sakurai 2016 (OMK, STELLAR) | Same, disc rates | Simulated and smoothed, 0.1–0.3 | η 0.1; 2 M☉ | None | No | X 0.72, Y 0.28 | Rate; no onset mass |
| Hosokawa 2016 (OMK, STELLAR) | Final masses | Simulated, 10⁻⁴–0.1 | η 0.01; 1 M☉ | Depletion time under the main-sequence life | No | n/s | No matched pair |
| Woods 2021 (KEP) | Final masses | Simulated, means 0.06–0.19, against constant models | Cold; 10 M☉ | n/s | No | Primordial, no values found | Rate; final mass only |
| Nandal 2023, 2306.17223 (GEN) | Critical rates | Ten simulated, from 7.5 × 10⁻² | Cold; 2 M☉ | Place on the HR diagram | X_c at one epoch | X 0.7516, Y 0.2484, D 5 × 10⁻⁵ | Mass fixed; rate |
| Nandal 2024a, 2309.04435 (GEN) | Late evolution | Smooth variable and constant 2.62 × 10⁻⁴, both to 917 M☉ | Cold; 2 M☉ | 10⁻³ of central fuel; joining | Fuel mark | As above | Smooth; not matched before onset; rate |

Conditions on C4's G2 pass:

- *Attribution.* Only Smith 2012 calculates that the radius effect depends on the boundary.
  It is one group and older than ten years, so it is not used and does not fail G2. Hosokawa
  2013 and Sakurai 2015 say retained heat matters below about 100 M☉, at 0.1–1 M☉/yr, and
  C4's onset masses lie there. A C4 result therefore holds for cold accretion only.
- *Matching.* Delivered mass must match over the time before onset. Two histories with the
  same final mass reach the ZAMS at 120 and 34 M☉ (Nandal 2024a) because their earlier
  rates differ. A pair matched only at the end would find a trivial difference.
- *Runs, an estimate.* S06 about 6 (fiducial, quarter rate, two mesh, two timestep); S02's
  controls 3; S03's pair at two mean rates 4, with mesh and timestep tests of one pair 4.
  One trial bursty run in S06, not scored. Total 18 of 20. S03's other contrasts are not in it.
- *Engine.* The pilot ran a constant 1.1 × 10⁻³. A varying rate, the fiducial rate and any burst
  above 10⁻² are untried here from a 1 M☉ seed. Hosokawa 2016 did it with another code.
  A failure to converge would end C4.
- *Near the critical rate.* Haemmerlé 2018a finds that at 10⁻² M☉/yr the treatment of the outer
  layers decides whether a cold-boundary track bloats (one group, under ten years old). A mean
  rate between about 4 × 10⁻³ and 10⁻² could give a difference caused by that treatment. This
  is a condition on the choice of rates (5.1), not a G2 failure, since 10⁻³ lies clear of it.

### 4.4 Single-source rows, disagreements and limits

- *Single-source or one group, and not used:* Smith 2012's boundary effect; Hosokawa 2013's
  surface-light statement; 1711.09916's two marks; Eriksen 2020's lower E0 width; Ogata
  2009's rate; Kibédi 2020's +34% (contradicted).
  None decides a gate while unused. Two would if used: Smith 2012 (C4 G2) and Ogata 2009 (C2 G3); see 4.5.
- *Disagreements kept:* HOY12's 10⁻³ track has burning starting from just after 30 to about
  50 M☉ in four accounts; joining is about 50 (OMK) and 60 M☉ (GENEC); at 1 M☉/yr burning
  and halted contraction are one point or a factor of 7–10 apart. The critical rate is given
  as 4 × 10⁻³ (shock boundary), about 10⁻² and 2.5 × 10⁻² in the papers read.
- *Search limits.* 914 hits were not screened beyond titles and the step 3 keyword filters, so
  a study worded unusually could be among them (amendment 3). Five papers of 3.8 stay partly
  read (amendment 17). Curves were not digitized. Coverage is English and mostly arXiv. The
  flagged abstracts of the 768 papers citing the nearest priors were not all read (4.5).
- *Definitional uncertainty.* C4 is also uninteresting if its effect is below that of the
  onset definition. At 1.1 × 10⁻³ the pilot's share and fuel marks differ by up to 3.8%, and CN
  takeover precedes the fuel marks by up to 6.5%, both under `U`; no other rate is known.

### 4.5 Counterexample pass

Made by the executor after 4.1–4.4 were drafted, in the same session, read-only on the evidence. It is not an
independent review. It rechecked the decisive C4 rows against the papers' text, recomputed the
arithmetic, and looked for papers that would overturn a result.

| Attempt to overturn | Result |
|---|---|
| C4 G1: a bursty matched-mass onset test exists | Not found. Sakurai 2016 is the closest design: the same delivered mass, raw and averaged over 10³ yr, both run through a stellar code. It is at 0.1–0.3 M☉/yr and gives no onset mass |
| C4 G1: other wording, among the 768 papers citing 14 nearest priors (24 without abstracts) | A search for matched, mean-rate or constant-rate comparisons matched none. Of 61 flagged as accreting primordial stars, titles were read for all and the abstracts of about a dozen that were not already known. Two were opened: 2402.03428 (the 2306.17223 histories and one constant model of another mass) and 2603.21714 (MESA, 2 M☉ seed, constant 0.01–1). Neither is a matched test |
| C4 G3: two independent groups exclude an effect | Smith 2012 (radius converges once contraction starts) and Nandal 2306.17223 (same HR position at equal mass) agree that history is forgotten after contraction, but neither measures onset mass, and Nandal 2024a's 120 and 34 M☉ show that onset mass can depend on the earlier rate. Hosokawa 2016's appendix, "comparable", is one group, unmatched. Not excluded |
| C4 G2: retained heat controls the burst effect | Smith 2012 alone. If Peter chose to use it, C4 would fail G2 for that cause, no candidate would be go, and the decision would be **rescope** (C4 passes G1 and G3; a bounded cause, the boundary) |
| C4 G2: the budget | 18 of 20 is an estimate. At 17 or fewer runs C4 fails G2 as estimated |
| C2 G3: a rate change large enough | Ogata 2009 is large enough (1.5 × 10⁶ at 10⁸ K) and is the only candidate. It is one group, over ten years old and contradicted by three groups that share no author with it, two of which reproduce it as an artefact, so by amendments 4 and 9 it is not used. If Peter used it, C2 would pass G3, G2 would need a temperature-dependent rate, since the stock factor is constant, and the lane result would still be go, with C4. Recomputed: −0.57%, +0.23%, 3.6%, 1.2^51.3 = 1.15 × 10⁴, and a T_c slope below M^0.03 for 20% from +34% |
| C1 G3: usable evidence of `U` | Not found. The Haemmerlé 2019 support was removed. HOY12 says the star "still shines largely by releasing its gravitational energy" after ignition, but it is the same group as Hosokawa 2013 |
| C1 G1: a definition comparison | A search of the 768 abstracts for onset definitions matched one paper, on B-type supergiants |
| C3, C5 | The G2 rules stand unless Peter sets a hot boundary in scope or the bridge is resolved |

The pass changed one entry (C1's G2 note) and no result. Two things could change the lane
decision: Peter's use of Smith 2012, or a smaller run budget.

### 4.6 The other prior studies

Columns as in 4.3; citations and depth are in 3.1. "n/r": not recorded in the reading made.
Boundary and composition entries come from the papers or the audit's
[notes](notes/classic_accreting_models.md). Not read again for this table.

| Study (lineage, solver) | Question | Rate and history (M☉/yr) | Boundary, seed | Onset mark | Fuel | Composition |
|---|---|---|---|---|---|---|
| OP03 (OMK) | Critical rate | Constant ¼–2 × 4.41 × 10⁻³; one declining | Shock; 0.01 M☉ | CN circles, no threshold | No | X 0.72 (0.70 hot), with D |
| Yoshida 2006 (OMK) | Simulated rate | Simulated and scaled | Spherical, OMK scheme; n/r | CNO onset | n/r | n/r |
| Hosokawa & Omukai 2009b (OMK) | Metallicity and feedback | Model, mass-dependent | Shock, opaque envelope; n/r | 80% of L* | n/r | n/r |
| Hosokawa et al. 2010 (OMK), solar | Disc accretion | Constant | Cold and shock; n/r | 80%; t_acc ≃ t_KH | n/r | Solar |
| HOY12 (OMK) | Rapid growth | Constant 10⁻³–1 | Shock; cold in tests; 0.05–2.5 M☉ | 0.1 L*/M* hatching; t_KH = t_acc | No | Primordial, D/H 2.5 × 10⁻⁵ |
| Ohkubo 2009 (NU) | To collapse | Declining fits | n/s; 1.5 M☉ | L ∼ L_n | No | X 0.753, with D, ³He, ⁷Li |
| Nandal 2024b (GEN) | All rates | Constant 10⁻⁶–10³ | Cold; n/r | Joining; t_form = t_KH; start of core burning | n/r | X 0.7516, with D |
| Sharda 2025 (MESA) | Magnetic limit | Simulated, three | n/r; 1 M☉ | 0.1% of central fuel | Fuel mark | X 0.75, Y 0.25 |
| Nandal 2025 (GEN) | Rotation, after accretion | n/r | n/r | X_c down by 10⁻³ | Fuel mark | X 0.7516 |
| Hosokawa 2013 (OMK) | Supermassive | Constant 0.01–1 | Cold with η 0–1; 2 M☉ | Depletion time | No | n/s |
| Haemmerlé 2018a (GEN) | Supermassive | Constant 10⁻³–10 | Cold; 2 or 10 M☉ | T_c locked, convective core | No; H-burning light plotted | X 0.7516, with D |
| Haemmerlé 2019 (GEN) | Maximum rate | Constant 1–10³ | Cold; 5 and 10 M☉ | Start of H burning, no threshold | No | Z = 0 and solar |
| Umeda 2016 (NU-type) | Final fate | Constant 0.1–10 | Cold; 10 M☉ | Core sustained, log T_c 8.2 | n/r | n/r |
| Herrington 2023 (MESA-HWW) | Grid of rates | Constant 10⁻³–1 | Cold, added surface pressure; 20 M☉ | Onset of CNO | X_c plotted | X 0.7516 |

The 3-alpha papers compute or measure a rate, or, for Ekström 2010 (GENEC), static stars, so
these columns do not apply.

| Prior result | Support | Independent? | Flag or disagreement |
|---|---|---|---|
| CN cycle, from carbon made in the star, halts contraction | OMK, NU, GEN, KEP, MESA-HWW papers above | Yes | None on this point |
| Joining near 50–60 M☉ at 10⁻³ | OMK about 50; GEN 60 and 63 | Yes, by authors | Different boundaries; rounded |
| Share marks are used | Hosokawa & Omukai 2009b; Ohkubo 2009 | Yes | Thresholds differ |
| Fuel marks are used | Sharda 2025; Nandal 2025; Nandal 2024a | Yes by amendment 9; tie noted | 0.1% and 10⁻³ differ slightly |
| Radius history forgotten once contraction starts | Smith 2012; Nandal 2306.17223, at equal mass | Yes | Neither measures onset mass |
| Onset mass depends on the earlier rate | Nandal 2024a (120 and 34 M☉); the rate trend in OP03, HOY12, Haemmerlé 2018a, Nandal 2024b | Trend yes; the pair, one group | Single source for the equal-mass pair |
| Long quiet phases let the star contract | Sakurai 2015, 2016; Hosokawa 2016 (re-bloating) | No, OMK | One group, 0.1 M☉/yr |
| Burst effect on radius depends on the boundary | Smith 2012 | No | Single source, over ten years: unsupported |
| Contraction powers the surface after ignition, fast growth | HOY12; Hosokawa 2013 | No | Over ten years: unsupported |
| 3-alpha width near the adopted value | Luo 2024; Rana 2024; Paulsen 2025 | Yes | Kibédi 2020 +34%; Eriksen's E0 gives −11% |
| No large 3-alpha enhancement above 0.07 GK | Nguyen 2012; Ishikawa 2013; Akahori 2015 | Yes | Ogata 2009 disagrees: 1.5 × 10⁶ at 10⁸ K, 95 at 1.5 × 10⁸ K |

## Part 5. Downstream proposal (2026-11-24, unapplied)

Text only. No other milestone is changed by it. Each item needs Peter's approval through the
requested-change procedure. Under 1.10 it covers C4 only, with parking for the rest.

### 5.1 Proposed text

**S06, narrowed to what C4 needs.**

> Depends on S07's recorded go (C4). Validate the cold-boundary MESA r26.04.1 track from a 1 M☉
> seed at the quarter and fiducial rates, with mesh and timestep tests frozen before they are
> run, and fill the second term of `U` from them. The first task reading the S05 export fixes
> FND-02 and FND-03 in a new schema version. First show that one bursty history runs from 1 M☉
> to 100 M☉ or past onset, whichever is larger, as a trial that S03 does not score; if it does
> not converge, stop and report. The
> shock-boundary comparison with OP03 limits the declared domain and is not a C3 test.

**S02, unchanged in substance.**

> Freeze the onset rule, persistence window and negative controls on the S06 tracks. Report every
> published mark (share, fuel, CN over pp, t_KH = t_acc, joining) on each track, at no extra
> run. The differences are recorded as the definitional uncertainty C4 is compared with. This
> is not a C1 result unless S07 is rescored.

**S03, narrowed to one contrast.**

> Run one bursty and one smooth history at each of two mean rates within 10⁻³–10⁻² M☉/yr, with
> delivered mass matched at common times before onset, not only at the end. Freeze burst
> amplitude, spacing and the matching interval before the first run; say which bursts exceed the
> bloating rate. Choose mean rates below about 4 × 10⁻³, or test the outer-layer treatment. Report the onset-mass difference against `U` and against S02's definitional
> uncertainty. A difference below either is a short null note. State that the result holds for
> cold accretion only. Not run: declining supply, steady-rate contrasts, retained heat,
> seed sensitivity. Budget: 20 runs across S06, S02 and S03; estimated 18.

**Parked:** C2, C3 and C5, and C1 as a separate aim. The smallest change that would reopen
each: C1, usable evidence or a new run at about 4 × 10⁻³ or above 10⁻² M☉/yr; C2, a usable
published rate uncertainty near 10⁸ K of order 10⁴; C3, a hot boundary approved and shown feasible; C5,
the M13→M14 bridge.

### 5.2 Owner questions, for when Peter wants them

None blocks S07's closure. Until answered, the defaults above hold.

1. Approve, change or decline 5.1.
2. Run budget of 20 and no hot boundary: keep, or name others.
3. S01's open row (independent structure with a matched thermal boundary): keep open, or
   withdraw as outside this go? The cold boundary cannot meet it.
4. FND-02 and FND-03: S06's first export task, as now registered?
5. May Smith 2012's boundary effect be used? Using it changes the decision to rescope (4.5).
