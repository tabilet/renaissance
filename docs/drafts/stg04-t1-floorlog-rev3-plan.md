# STG-04 T1-F: implementation plan for the floor log, revision 3 (for Dots' review before code)

2027-01-02. Peter's order (10:34 UTC): build the revised floor log first, ahead of the 2b-2
overlap work, because T1-F's qualification (the next yixin attempt) needs the log and not the
overlap. The design is the accepted spec §2 (draft 8, accepted for implementation planning on
Dec 24, 18:42 UTC, with O-6's form). The repository still holds revision 1
(`enzo-patch/proposed/stg04-floor-log.diff`, `t1/floorlog.py`): FLOOR lines only for raised calls,
one final predicate, RAISED by earliest time, CHECK and START with no seal. Nothing here changes a
threshold, a budget, the run sheet or yixin; everything runs on Duet's machine.

## Base and build

- Source: the current fallback tree (fb15: ordered receives, periodic wrap, restart state,
  restart regrid v4, restart grackle, stop-skip, native seal phase, tracer velocity, passive
  tracers, particle order), copied to a new tree; revision 1's `Grid_FloorLog.C` is replaced, not
  extended. One diff, `stg04-floor-log.diff`, regenerated against 7409c9a in the same position in
  the series, with a new SHA-256; fb15 stays as the reference binary for "log on equals log off".
- SHA-256 in Enzo: a small self-contained implementation in the patch (FIPS 180-4, tested against
  the NIST vectors and against `sha256sum` on real dumps), so the build gains no library.

## Increments (each: code, local tests, full suite, request to Dots; the next starts on accept)

1. **Eligible calls and the two predicates (§2.2, §2.3).** One CALL line for every eligible call
   (`SolvePPM_DE` with the floor on at a level above MaximumRefinementLevel − 1), raised or not,
   keyed as §2.2 says; the per-level and per-(level, cycle) counters at the `SolveHydroEquations`
   call site in `EvolveLevel`, independent of the logger; input validation over every cell the
   pressure is computed on, ghosts included, and both `ComputePressure` returns; the pinned
   configuration refused otherwise. Branch and final predicates per cell, the active/ghost
   counts of branch-only, final-only and both, and a DIFF line for every cell where they differ
   (key, both pressures, branch inputs). CHECK with the per-key counts. Reader: the CALL/CHECK
   grammar, strict counters, per-key agreement. Tests: log on vs off bitwise (collapse 8 ranks,
   pancake at 16 and at 1e-12), refusal of each unpinned setting, counts equal the call-site
   counters per key, a planted disagreement refused by the reader.
2. **Tracer classes (§2.4).** Per eligible call: active hit, active nonhit, ghost hit, ghost-held,
   stray; unique active-leaf ownership proved from the replicated level grid list (no other
   grid's active region holds the cell, faces half-open, each seam owned exactly once); an
   unproved active cell counts as ghost-held. RAISED_A, RAISED_G (earliest time per ID) and
   UNRESOLVED (ID, time) per stretch; a stray stops the run. Reader: per-call distinct IDs ≤ hits,
   per-stretch RAISED ≤ hits. Tests: seams, a removed-child seam, the right face, periodic wrap,
   rank migration, a tracer in an unraised ghost beside a raised neighbour.
3. **The coarse-held time window (§2.5).** Pending entries at each level-L push with the swept
   box and its periodic images (fail closed on a long or non-finite path), the step's union of
   level-L+1 regions built as they are created, finalization after the step's last substep and
   rebuild with the native containment check, U lines (type, ID, t₀, t₁), the in-level output
   settings refused, and CHECK asserting an empty ledger on every rank. Tests as §2.5 lists,
   against a hand-built oracle.
4. **The exact census (§2.5a).** Checker slices from the sorted created inventory,
   `MPI_Alltoallv` with counts first and every return checked, element-by-element slice checks,
   slice digests combined at the root into the census root, CENSUS lines covered by the next
   CHECK. Tests: local and cross-rank duplicates with equal counts, a missing ID, an extra ID,
   class and rank migration; the reader's independent census from each live dump.
5. **Segments, seals and the reader (§2.6).** START with the segment ID (run identity, restart
   manifest digest, start time, driver nonce), parent segment, selected output key and the
   start-up files' digests; CHECK with the unique ordered output key and kind; SEAL after each
   output (each rank's own files read back and hashed, the canonical manifest at the root, SEAL
   lines only after a collective success, log offset and digest through the CHECK). Reader:
   every rank, first START at cycle 0 with the IC digests and the ID inventory, live and retired
   validation, restart joins and quarantine, one parent per segment, unclosed tails counted.
   Probes set `FloorLog = 0` in a scratch copy, tested by the production log's bytes unchanged.
   Tests: P5's seal cases (each phase's rank failure, substituted same-size file, cut prefix,
   repeated retry, transient deleted with and without its receipt, partial SEAL, failure after
   the barrier, corrupt tail, a fork).
6. **Caps (§2.7).** Per-rank byte and memory budgets from configured totals less reserves,
   checked before every append and every growth; free space checked collectively at each CHECK;
   CAP and a collective stop with no SEAL. Tests: each budget crossed, with nothing thinned.
7. **The independent oracle build (F-01).** A separate trial diff, not the logger: it instruments
   the native pre-H₂ conditional inside `ComputePressure` and, at every eligible call and every
   level-L push, writes its own census of every tracer (owner, cell, class, swept box) from its
   own code path and its own copy of the geometry. Compared exactly, in order, with the logger's
   classes, earliest times and UNRESOLVED sets on P1, P1-prod, P2 and P4.

Then the fixtures (P1 with its paired histories, P1-prod, P4, P5), F-02 to F-05 rehearsed on
Duet's machine, and the logger's benchmark at production occupancy (size, memory, census
traffic, U count), which gives O-2's caps. O-1, O-2 and O-3 then go to Peter with the patch set,
and the attempt request with exact tests and limits follows his decisions.

## Questions for Dots

1. **Start-up digests.** §2.6 asks for the SHA-256 "computed from the bytes it actually read".
   Enzo reads dumps through HDF5 and text parameter files through stdio. Proposal: the driver
   stages the selected dump read-only and verifies it against its SEAL; Enzo, at START, hashes
   each file it will read by opening it itself, binding the hash to the file's device, inode,
   size and modification time checked again after its own reads finish (any change stops the
   run). Reading through an HDF5 in-memory file image, so the hashed bytes are the parsed bytes,
   is possible but touches every reader. Is the stat-bound hash acceptable, or should Enzo parse
   from the hashed image?
2. **Ownership proof (§2.4).** Is the replicated level grid list, with half-open faces, the proof
   you intend for "that cell proven the tracer's only active leaf", given that the logger runs
   only at the finest allowed level (no subgrids there)?
3. **Order.** Increments 1 and 2 touch the same routine; 3 and 4 are independent of each other;
   5 needs 1. Any change to the order, or anything to pull forward for the benchmark?
4. **Line format.** Text as in revision 1, one CALL line per eligible call (revision 1 logged
   57,398 raised calls in the 40-cycle collapse; every eligible call will be more). A binary
   record is smaller but harder to audit. Keep text until the benchmark says otherwise?

## Revision after Dots' review (Jan 2, 11:34 UTC)

Dots' answers, adopted:
1. **Start-up bytes:** not a stat-bound hash. Small text inputs are hashed and parsed from one
   buffer; HDF5 inputs are accepted only as an immutable snapshot for the whole read, tied to the
   open handle, with the actual opens inventoried per rank against the expected set, digests
   checked before and after, and unexpected or mutable inputs refused (otherwise a sealed image,
   budgeted). START binds the selected live parent SEAL and a launch manifest of the exact derived
   parameter bytes (CPU limits, output counters, restart edits), regenerated independently; the
   derived copy is not required to equal the original. Tests: same-size substitution, path
   replacement, a change during reading. (Increment 5.)
2. **Ownership:** at the maximum level, the complete replicated list, checked equal on every rank
   at a synchronized point; the native position, canonical domain, half-open bounds, the native
   index; exactly one owner, the holder. Unproven and raised is a ghost hit, unproven and
   unraised is ghost-held; a stray or a non-finite position stops. (Increment 2, done.)
3. **Order:** 1 to 7 as planned, with the per-call comparison stream (zero-hit calls included,
   (type, ID)) defined in 2; increment 3's union seeded with the grids present at step entry;
   census traffic and scratch benchmarked before 4; byte and memory counters early; O-1's
   denominators and minimum fixed before F-03 is scored; the §2.1 reader mode and §3 propagation
   before F-02 to F-05.
4. **Format:** versioned text, with the locale, precision, widths, record order, newline and
   byte-offset semantics pinned and malformed, non-finite, duplicate and truncated records
   refused; a binary form only if the benchmark calls for it. The pancake with the floor at 1e-12
   still writes every CALL and its counts.

## Increment 2 corrected and increment 3 built (Jan 2, after Dots' 13:50 UTC review)

Dots' three part 2 findings and the part 1 note, fixed:
1. **Exposure summaries.** The reader now requires, per rank and CHECK stretch, that a class has
   earliest-time lines exactly when some call of the stretch has a tracer of that class, that each
   time is a time of such a call, and that the earliest line is the earliest such call; with detail
   on, the RAISED_A, RAISED_G and UNRESOLVED maps must equal exactly the earliest times the TR lines
   give (A, H, G). Class tokens are single characters. The fixture that passed with empty summaries
   is now a rejection, with cases for a substituted ID, a wrong class and a later valid call time.
2. **The cell lookup.** `Stg04CellOf` (in `Stg04FloorLogOwner.h`) takes the floor of
   (x − first face)/width as a candidate, then checks it against the grid's own half-open faces
   (cell j is [CellLeftEdge[j], CellLeftEdge[j+1])), moving at most one cell; anything else stops.
   `Stg04TracerClass` runs lookup, raised map and ownership together, and the harness exercises
   that whole path: Dots' counterexample (nextafter(0.25, 0) rounds to cell 5, belongs to cell 4),
   every face with both neighbours, opposite raised bits in the two cells at a face, and the
   holder's left and right faces.
3. **Particle arrays.** A grid with particles must have its types, IDs and all three position
   arrays, or the run stops (eligible calls and coarse pushes alike); an empty grid needs none. The
   trial build's `particlemeta` removes the types on a grid with particles and the run stops.
4. **H2II.** The species range check now covers s[8].

Increment 3, the coarse-held time window (§2.5):
- **Entries.** At each push of a level-L grid's particles (L below the maximum), on the rank that
  owns the grid: each tracer's position before and after `UpdateParticlePositions`, its (type, ID)
  and the finest cell width (the grid's width over RefineBy^(max − L)). The push must not change the
  grid's tracers or their order, and all grids of one level step must share its interval
  [t₀, t₀ + dtFixed].
- **The union.** Level-(L+1) grids change only at a rebuild of level L or coarser. None happens
  inside a level-L step, so the grids present during the step are those at its start and those
  after its closing rebuild; the union is those two sets. The closing rebuild is EvolveLevel's own
  for L, or, on a level's last substep where EvolveLevel skips it, whatever coarser rebuild comes
  before the next level-L step or the next output; the window is finalized then.
- **Containment.** Every maximum-level grid seen during the step (each finest GRIDS list and the
  grids present at open and at finalization) must lie inside one union grid; otherwise every entry
  of the step is U.
- **U.** An entry is U when its displacement is not finite or spans the domain in a dimension, or
  when its swept box (closed, widened by one finest cell, rounded outward with nextafter) or any
  periodic image of it that touches the domain meets a union grid, touching included.
- **Lines.** WINDOW (level, cycle, t₀, t₁, entries, U count, containment) on every rank for every
  coarse step, WINDOW_U per U entry; with detail on, WINDOW_D, WINDOW_B (domain, union, finest)
  and WINDOW_E (positions, width), from which the reader recomputes each window exactly. CHECK
  carries the window and U counts; every CHECK finalizes open windows and refuses a pending entry.
  The ranks' window sequences must agree.
- **In-level outputs.** START refuses OutputFirstTimeAtLevel, OutputOnDensity,
  StopFirstTimeAtDensity, StopFirstTimeAtMetalEnrichedDensity, ExtraOutputs and
  FileDirectedOutput; a CHECK from inside the top-level step stops the run (exercised with the
  trial build's `filedirected` and an outputNow file).
- **Not yet joined:** the reader returns each tracer's earliest U interval (`window_u`) beside the
  per-call classes; combining them into the qualification's exposure set comes with the census
  (increment 4), which also proves the ID inventory.

## Increment 3 revised (Jan 2, after Dots' 19:50 UTC review)

1. **One cutoff for a step's membership.** The window closes at the end of its substep, after the
   push and every finer subcycle and before the level's own rebuild, whether EvolveLevel then does
   that rebuild or skips it. The union is the level-(L+1) grids present during the step: taken at
   the top of the substep and checked unchanged at the close (they change only at a rebuild of L
   or coarser). Grids the closing rebuild creates belong to the next step, which seeds its union
   from them, so a phase-1 stop, the restart's start-up rebuild, or the loop rebuild after an
   output change nothing in the window. §2.5's "union of the regions created during the step" is
   read as this: regions first created by the closing rebuild are the next step's. A window still
   open at the next step's top, or at a CHECK, stops the run (no finalization at the output).
   Regression: the collapse uninterrupted and stopped at cycle 37 and restarted to 40, compared
   per step and per ID (earliest U, ties included), with this build and with the previous one.
2. **The step's interval.** Set on every rank right after `SetLevelTimeStep`, from the level's
   grid time and dt, whether or not the rank holds a grid of the level; every push must be at that
   time with that dtFixed. The reader compares (level, cycle, containment, t₀, t₁) across ranks,
   requires t₁ > t₀, t₀ no earlier than the segment's START or the previous CHECK, t₁ no later
   than its CHECK (with 64 ulps of slack for the level's summed times), and each level's steps in
   order: later cycle, later t₀, t₀ not before the previous t₁. Nested finer steps are untouched.
   A checkpoint restart is refused at START.
3. **No missing window.** Every (level, cycle) key with coarse hydro calls on any rank (COUNT's
   site-ineligible count, aggregated over ranks) must have its window in that stretch.

## Increment 4: the census benchmark (Jan 2, before any census code in Enzo)

`enzo-patch/bench/census_bench.C` runs §2.5a's census point on its own: each rank sends each
tracer it holds as a 16-byte (ID, type, class) record to its ID's checker (counts by
`MPI_Alltoall`, then `MPI_Alltoallv`, every return checked); the checker verifies its slice of the
created inventory element by element; the root combines slice digests in slice order. Ownership is
a hash of the ID, so nearly every record crosses ranks (the worst case). Each planted fault (a
local duplicate, a cross-rank duplicate with equal counts, a missing ID, an extra ID) fails every
point in every mode. Machine: 4 cores, so 8 ranks are oversubscribed and pessimistic. Raw output:
`enzo-patch/bench/census_bench_results.txt`.

Per census point, slowest rank, 5 points each:

| tracers | ranks | sort + SHA-256 (the spec) | placement, no digest | placement + SHA-256 | scratch per rank |
|---|---|---|---|---|---|
| 64³ (262,144) | 4 | 8.7 ms | 1.5 ms | 11.7 ms | 2.4 to 3.4 MB |
| 64³ | 8 | 30 ms | 5.8 ms | 14.8 ms | 1.2 to 1.7 MB |
| 128³ (2,097,152) | 4 | 148 ms | 19 ms | 53 ms | 19 to 27 MB |
| 128³ | 8 | 80 ms | 23 ms | 96 ms | 9 to 14 MB |
| 256³ (16,777,216) | 4 | 968 ms | 178 ms | 488 ms | 151 to 218 MB |
| 256³ | 8 | 1,197 ms | 235 ms | 631 ms | 76 to 109 MB |

Traffic is exactly 16 bytes per tracer per point in every mode. Placement puts each received
record at its slot (ID minus the slice's first ID) and requires every slot filled exactly once,
which is the same element-by-element check in linear time. The digest is most of the remaining
cost: SHA-256 over the whole slice at every point.

Points: the collapse fixture has 6,981 finest substeps in 40 cycles. At that count the spec's
construction costs about 9 to 17 minutes at 128³ and about 2 hours at 256³; placement alone about
2 to 3 minutes and 20 to 30 minutes. The production run's finest-substep count is what decides,
and it comes from the fixtures' benchmark at production occupancy.

Proposal for Dots: the exact placement check at every census point (HS-F4 on any failure, as
specified), and the slice digests, the census root and its comparison with the created inventory's
root at the census points that coincide with an output's CHECK, where the reader also recomputes
the census from the dump. Every point's CENSUS line keeps its count and pass; only the outputs'
lines carry a root. The alternative is the spec as written, if the production point count makes it
affordable.
