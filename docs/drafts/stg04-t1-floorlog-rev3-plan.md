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
