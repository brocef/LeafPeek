---
verdict: accepted
judges: 1
---

# Review round 1

**Who reviewed:** Codex (read-only sandbox, confirmed from its session header) on origin/b-tables (f5af03b) against
origin/main.

**Codex: ACCEPT**, no defect on any point:
1. The invariants hold: the gender digit rule and its eleven pairs, 52 scroll kinds with four tiers each (218 IDs under 208
   names), all 105 names in pictures.json and all 106 meowdb references known, unique item and map IDs, the category rules.
2. It recomputed the 102 per-category losses, the 257 across-category losses and the 76 changed readings; the sampled changes
   (Blazing Eyes 1027096, Red "C" 3991002, Green "A" 3991026) follow OSMS's IDs and the never-guess rule, not wrong items.
3. Both Windows crops show "Iron Truncheon" and "1 for 26,666 mesos"; their assertions reproduce row 6 with ID 1322027.
4. Both about blocks record the source, client build, file sha256s, dates, counts and omissions; rebuilding from the kept
   files in memory reproduced both tables byte for byte.

## Autonomous decisions

- Accepted on Codex's review alone (Mac session): the change is a data refresh made by the project's own tool, and Codex
  re-derived it byte for byte and checked every invariant other code relies on. A second reviewer was skipped to keep to two
  workers at once, as the owner asked on 2026-12-14.
- The OSMS files used are kept in the git-ignored build/osms-2026-12-09/ of the main checkout.
