## Steps

1. **Write docs/compatibility.md** (new). Legend; tables for systems, how pictures arrive, window/display/UI Size, and readers by
   picture source; "Worth testing next"; "Keeping this current". Every mark taken from the evidence the spec lists. Done when
   every row has one mark and an evidence link (spec criterion 1).
2. **Check the links** with a one-off script (not kept) that resolves every relative link in docs/compatibility.md against the
   repository. Done when none is missing (criterion 2).
3. **AGENTS.md "Working here"**: one line saying that a change to what LeafPeek supports (systems, picture sources, window sizes,
   UI Size, a reader's limits) updates docs/compatibility.md. Done when the line is there (criterion 4).
4. **README.md**, only after the lead's "README committed" message: add a link in "Status and limitations" (end of its first
   paragraph) and an entry in the "Documentation" list. Done when both links are there and resolve (criterion 5).
5. `tcw validate` (criterion 6).

## Documentation Sync
The project declares no documentation entries (`tcw work docs`), and AGENTS.md has no Documentation Sync section; none fire.
Steps 3 and 4 are this item's own document changes.

## Verification
- Criterion 3 (no mark contradicts the capability records or the design) cannot be checked by a test; the review stage
  spot-checks the marks against the linked evidence.
- `.venv/bin/pytest` is not affected (no code or test changes); it is not run for this item.
