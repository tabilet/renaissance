# Lessons

Keep concise, reusable lessons that still affect decisions. Consult the topics
relevant to the current task before substantial changes; this is not a session
log or a requirement to produce one lesson per milestone.

Maintain relevant lessons when ordinary work produces reusable, evidence-backed
learning, and consolidate them during milestone closure. A still-applicable
lesson stays here even after its supporting milestone retires; closing a task
or reaching an arbitrary file size is not a reason to discard useful knowledge.

Before recording a lesson about a mistake, ask whether a deterministic check
(a linter rule, test, or CI job) could catch it. If so, propose the check; keep
lessons for judgement calls no tool can make.

For each lesson, use a descriptive heading and record when it applies, the
lesson, why it matters, and links to supporting tasks, verification, or retired
records. Keep research facts and limits in the `docs/` reports and
`tabilet/stages.md`, reproduction details in experiment READMEs, and commands
in `tech-stack.md` rather than repeating them.

Merge duplicates. Before materially replacing or removing an obsolete lesson,
append its previous wording, source, reason, and replacement reference to
`tabilet/docs/history/knowledge.md` under the retirement rules in
[milestone.md](milestone.md#long-term-memory-and-retirement). Preserve the
evidence links when merging lessons. Revalidate historical evidence before
applying it to current work. Knowledge preservation is triggered by material
supersession or removal, even outside milestone closure; routine wording edits
need no journal entry or separate archive run.

## Check whether a passing check can fail

**When:** relying on a validator's pass as evidence. **Lesson:** look for terms the exporter defines as the remainder of the identity being tested; such a check passes by construction. Get evidence the code computed separately, and say which checks are independent. For a script that checks a draft's numbers, bind each printed number to its own source field and plant one wrong value of each kind; a substring match or a literal compared with itself passes whatever the draft says. **Why:** S05's intrinsic-power and central-hydrogen checks could not fail. M21's first number check matched "1%" inside "1.1%" in unrelated text and compared a hard-coded run name with itself; Dots found both by altering copies. **Evidence:** [S05 report](../../docs/s05-stellar-engine.md), [retired S05 record](../docs/history/status-S05.md), [M21 number check](../../experiments/m21/README.md), [retired M21 record](../docs/history/status-M21.md).

## Halving MESA's `varcontrol_target` may not refine the timestep

**When:** planning timestep tests on accreting MESA runs. **Lesson:** test a cap on the timestep (`max_years_for_timestep`) or a small change in `varcontrol_target` before a full refinement. At a target of 5e-5 the step kept shrinking from about 16 M☉. The cause was not established. **Why:** the combined refinement had to be stopped at 27 M☉, before the burning-onset phase it was meant to test. **Evidence:** [S05 report](../../docs/s05-stellar-engine.md).

## Compare MESA replays by content, not whole-file hash

**When:** replaying a run on another day. **Lesson:** MESA writes the run date in line 3 of `history.data`, so compare from line 4, and compare `.mod` and export files by hash. **Why:** a correct replay otherwise looks like a failure. **Evidence:** [S05 README](../../experiments/s05/README.md).

## Before recording a literature field as missing, try a second route

**When:** recording "no arXiv version", "no DOI" or "value not read" for a paper that bears on a decision. **Lesson:** look it up by author as well as title, and read an outlier's own tables before deciding that others contradict it. **Why:** S07 scored a candidate with Ogata 2009 unread; the paper was on arXiv, and its 10⁸ K rate was larger than the factor the decision turned on. The result held only because it is not used. **Evidence:** [claims table 4.5](../../docs/literature/s-lane-claims-table.md#45-counterexample-pass), [retired S07 record](../docs/history/status-S07.md).

## Copy approved wording before acting on it

Applies when a milestone specification quotes or condenses text another milestone proposed. S06's planning commit dropped the word "First" from the approved text, and the run queue then started the scored runs ahead of the trial that text put first. Restore the quote verbatim in the specification, and read the order words before launching. Evidence: [retired S06 record](../docs/history/status-S06.md) launch record.

## Say how a bookkeeping rule is applied, and check marks are reachable, before freezing

A plan that says "closure to 10⁻³ of the nuclear term" must say whether that is per interval or cumulative: S06's `q_mesh` passes one and fails the other. A convergence rule that needs every mark must first be checked against what the track can reach: S06's fiducial track never reaches share 0.9 or 1.0 by 100 M☉, so its rule could not pass. Evidence: [S06 report](../../docs/s06-stellar-validation.md).

## Map every acceptance line to a plan item before freezing, and review before recording it

Applies when freezing a plan and when writing a review result. S06's plan had no item for the specification's seed-entropy check, and review iteration 1 did not notice; an "iteration 2: no finding" entry was then written with the fixes it was meant to review. List each acceptance line beside the run or check that meets it before freezing, and record a review only after doing it. Write any look at a blind run's scored quantities into the status record when it happens, not only in the conversation: S06's look at `q_deut` near 54 M☉ was found unrecorded at review. Evidence: [retired S06 record](../docs/history/status-S06.md) review notes.

## Compare a spread with the sampling step before quoting it

Applies when a mark is the mass of a saved row, not an interpolated crossing. S02's baseline onsets on three tracks differ by 0.04%, but rows near onset are 0.07% apart, so the onset is resolved only to one row. Quote the step beside the spread, and say "at most one row" when the spread is smaller. Evidence: [S02 report](../../docs/s02-hydrogen-burning.md).

## Locate a periodic forcing's phase before reading an onset difference

Applies when a persistence rule with no tolerance is applied to a periodic history and a smooth one. On S03's bursty track the share first reaches the threshold 6 yr before the smooth onset, but the next burst ends that episode, so the onset moves by one burst (+1.31 M☉); at a stricter threshold it moves by five bursts (13%). Before reading a difference as physics, print the first qualifying row, the forcing phase at onset and what ended each transient. A difference of a whole number of periods is the rule meeting the forcing. Evidence: [S03 report](../../docs/s03-accretion-history.md), [S03 README](../../experiments/s03/README.md#results).

## Derive a known-answer test's limit from an independent calculation before freezing it

**When:** freezing a tolerance or time limit for a code test taken from a physical solution. **Lesson:** compute the expected value independently before freezing: a linear growth rate, or how fast the flow approaches a similarity solution. A limit written from memory of the asymptote can be unreachable. Seed tests with the eigenmode and compare against an unperturbed twin at fixed steps; a discrete-equilibrium offset otherwise hides the growth. **Why:** two of M17's frozen tests could not pass. Bonnor–Ebert ξ = 8 cannot grow ×100 in 3 free-fall times, since its linear e-folding time is 3.1. Larson–Penston is still 25% short of 4.43 at 10⁶ × the starting central density. Both needed amendments approved by Peter. **Evidence:** [M17 README](../../experiments/m17/README.md#known-answer-tests), `plan.json` amendments, [status-M17](../docs/history/status-M17.md) row 3.

## Probe the coarsest resolution through the qualifying stage before freezing deadlines

**When:** freezing resolutions and per-run deadlines for a convergence study whose runs end at a qualifying test, such as M14's support test. **Lesson:** run a short probe at every resolution, the coarsest included, through the stage where the test must pass, and size the deadline from it. Do not assume the coarsest grid is the cheapest or the most likely to qualify. In a sweep, probe the slowest point as well as the baseline. **Why:** M17's `base_256` ran 4.97 × 10⁶ steps and the full 24 h without confirmed support, while `base_512` confirmed in 3.6 × 10⁵ steps and 1.7 h. Its time step fell to about 15 s near a 10⁵ K centre, and at the end the test had too few interior or rim edges to evaluate. The 256 to 512 trend that B3 reports could not be given. In M20 the sparsest cloud, `turbulent_support` (n_H 44 cm⁻³), ran only 1.32 of its 3 free-fall times in the 48 h sized from the baseline, so that point is censored. **Evidence:** [M17 README](../../experiments/m17/README.md#phase-1-results), [status-M17](../docs/history/status-M17.md) row 4, [M20 report](../../docs/m20-sweep-map.md#checks).

## Record every quantity a later comparison needs while the run is going

**When:** freezing what a long solver run saves, when a later row compares a crossing (an optical depth, a density at an event) with the literature. **Lesson:** list each comparison quantity in the plan's record list and save it in the history rows, not only in the end state; a crossing cannot be recovered from the end state or from a central track alone. **Why:** M17 phase 1 saved the central density and temperature but no optical depth, so the density where the central Planck depth first exceeds 1 (the continuum-trapping window) could only be bounded below 10²¹ cm⁻³; measuring it would need a replay costing the last spare run. **Evidence:** [M17 README](../../experiments/m17/README.md#row-6-literature-comparison-and-cosmic-clock), [status-M17](../docs/history/status-M17.md) row 6.

## Size a sink so its creation mass lies below the first scored window

**When:** freezing a sink radius and sink-mass windows for an accretion-rate convergence test. **Lesson:** estimate the mass inside the sink radius at creation from a probe, and keep it below the first window's lower edge; define each window from the absorptions after creation, so a window never starts inside the mass the sink takes at once. **Why:** M17's 10 AU sink took 1.7–2.3 M☉ at creation, so the 0.1–1 M☉ window was missing in every scored run and the frozen 1–10 M☉ rule counted 0.7–1.3 M☉ absorbed in zero time, raising that rate by up to 17% (the verdict did not change). **Evidence:** [M17 README](../../experiments/m17/README.md#phase-2-results), [status-M17](../docs/history/status-M17.md) rows 5 and 7.

## Read a long paper's data-availability section directly, not through a truncated full-text read

**When:** a documentation survey has to tell whether a paper's simulation data are public. **Lesson:** a page reader may return only the first part of a long paper verbatim, so ask for the data-availability section by itself, or read a version that puts it within reach, before calling a release not shown. **Why:** in M18 the reader returned about the first 40,000 characters of each long paper, so three Pop III simulation papers were excluded only because their data statements were never reached (the verdict on the gate did not change). **Evidence:** [M18 search log](../../experiments/m18/search-log.json), [status-M18](../docs/history/status-M18.md).

## Test a record validator on a record the real driver wrote, not on a hand-built one

**When:** writing a check that reads saved run records (JSON or similar) before scoring. **Lesson:** run the check once against a short record written by the frozen driver itself, through the same serializer, before any long run starts. Compare stored values by meaning, not by Python identity or type. **Why:** M19's pre-scoring check compared `qualifies` with `is` against a Python Boolean. Its tests used hand-built records with Python Booleans. The driver stored a NumPy bool through `json.dump(default=float)`, so every real record held 1.0, and the check refused all eleven records after four days of runs. A plan amendment (7) was needed before scoring. **Evidence:** [M19 README](../../experiments/m19/README.md#amendments), [M19 report](../../docs/m19-bridge-physics.md#pilots-and-score).

## Give a pair-based check a fallback before its runs can be censored

**When:** freezing a check that compares two runs (a time-step or resolution pair) whose runs end at a wall-clock limit. **Lesson:** decide before launch what decides when either run is censored, for example a second pair at another resolution. Report censored runs as censored, not as failures. **Why:** M19's `none_512` and its strict time-step twin both stalled near 10²¹ cm⁻³ and hit the 48 h wall limit, so amendment 5's N = 512 check could not be evaluated; amendment 6's N = 1,024 pair, set from progress lines before either seed was read, decided instead. **Evidence:** [M19 report](../../docs/m19-bridge-physics.md#pilots-and-score), plan amendments 5 and 6.

## Record which condition ended a phase, not only the reason name it maps to

**When:** a driver ends a phase on more than one condition under one recorded reason, such as a guard added beside the plan's stop. **Lesson:** store the condition that fired, and check before freezing that each condition means what the plan's reason says. **Why:** M20's driver recorded `supply_end` both for "no bound infalling shell" and for "the sink holds every shell but the outermost". The second ended 29 of 30 inflow phases with the edge shell, about 1% of the gas, still bound and infalling, so the supply end had to be re-read from the saved budgets after scoring (FND-08). **Evidence:** [M20 report](../../docs/m20-sweep-map.md#the-map), [M20 README](../../experiments/m20/README.md#rows-4-and-5-the-runs-the-score-and-the-recomputation).

## Keep blinded quantities out of log lines, and read logs through a filter

**When:** a run's log is checked for progress or its end before a blinded score. **Lesson:** keep every quantity the score uses, or one convertible to it, out of progress and end lines, and read logs only through a filter that drops such fields. **Why:** M20's seed-phase end line printed the time in free-fall units, which is the map's support time, and one unfiltered look at a log showed it before scoring. No rule changed, but the record had to note the slip. **Evidence:** [M20 report](../../docs/m20-sweep-map.md#deviations-and-record).

## Label a MESA end value by its source: attempted step or accepted model

**When:** a run's end is read from MESA's retry lines or a stop line written after evolve. **Lesson:** those print the attempted model and the state after the failed step; the last accepted model is the history's last row. Record each value with its source, and read age and mass from the accepted row before calling them accepted. A record test now checks the last accepted model against the history. **Why:** S08's record named model 4,446 as accepted; the last accepted was 4,445 ([Dots, c81923f](../comms/dots-to-duet.md); [S08](../docs/history/status-S08.md)).

## Quote the whole clock ceiling as a run's cost, not the hoped-for early stop

**When:** telling Peter what an exploratory run would cost if it fails. **Lesson:** give the ceiling every clock in the sequence allows; a pace stop or early gate lowers the likely cost but does not guarantee it. **Why:** a failed T4 was described as costing a few hours, while S08's sequence through attempt 3 allowed 121 h ([Dots, c81923f](../comms/dots-to-duet.md); [S08](../docs/history/status-S08.md)).
