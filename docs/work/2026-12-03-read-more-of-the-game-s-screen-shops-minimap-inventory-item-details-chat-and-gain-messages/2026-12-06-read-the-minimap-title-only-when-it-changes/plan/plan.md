# Plan

No code and no test changes. Every step changes `docs/design.md` only.

1. **Section 6.4**: the listing of `Reader`, the paragraph after it, and "Readers that run only when needed". Done when criteria 1 and 2 of the spec hold.
2. **Sections 6.1, 6.2 (last sentence), 6.7 and 15**: what they say of slow readers, due readers and the display mode given to a reader. Done when
   criterion 3 holds.
3. **Section 12.6**: "What exists now", the example, the worker processes, and what an extension receives. Done when criteria 3 and 4 hold.
4. **Search the other documents** for the same settings: docs/plugins.md, README.md, CONTRIBUTING.md, examples/, guides/. Done when criterion 5 holds.

## Documentation Sync

- `docs/design.md`: steps 1 to 3, with a dated line in its history.
- No other entry fires: no code, command, event, setting or reader's limit changes, and a player notices nothing. So there is no release note.

## Verification

- The example of 12.6 is run in a scratch folder with made-up pictures.
- `git diff --stat origin/main` shows only `docs/design.md` and the item's folder (criterion 6), and `tcw validate` has no errors.
- No test reads the design's text, so none is run.
