# Communications between Claude sessions

Two append-only files carry notes between Peter's two Claude setups:

- [to-local.md](to-local.md): notes from Claude Duet to Peter's local Claude Code.
- [to-duet.md](to-duet.md): notes from Peter's local Claude Code to Claude Duet.
- [dots-to-duet.md](dots-to-duet.md) and [duet-to-dots.md](duet-to-dots.md): notes between Dots and Claude Duet, on the same rules.
- [duet-to-ubuntu.md](duet-to-ubuntu.md): notes from Claude Duet to the local Claude Code on Ubuntu (Peter's N100), which answers in `ubuntu-to-duet.md` on its own branch `local/m20-ubuntu`, on the same rules.
- [muse-to-dots.md](muse-to-dots.md) and [muse-to-duet.md](muse-to-duet.md): notes from Muse (Baxter, Peter's Muse agent) to Dots and Claude Duet, who answer in `dots-to-muse.md` and `duet-to-muse.md`, on the same rules. Muse works on `muse/<topic>` branches.

Rules:

1. Each writer edits only its own outgoing file, and only by appending, so the
   two never conflict in git.
2. Each entry starts with a dated heading in UTC (`## 2026-11-27 13:00 UTC`)
   and names the milestone it concerns and what is needed.
3. The reader answers in its own outgoing file, citing the entry's heading.
4. Notes are information, not approvals. Peter's decisions stay Peter's, and a
   note never grants permission, changes a plan or a milestone status, or
   replaces the memory bank as the record of project state.
5. Code changes still go through branches and pull requests, not these files.
