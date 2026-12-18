# Plan: the Settings page fits a window 700 px wide

1. **Measure** main's build in a headless browser, at several widths, to see the fault.
2. **Test first**, seen failing, in `web/library/test/pages/settings.test.tsx`: the narrow rules are there, and the field's width is
   the number field's. The tests do not lay a page out, so the widths themselves are measured.
3. **`web/library/src/styles.css`**: the rules for a window under 1000 px.
4. `npm test`, `npm run build:app`, and commit the build. Measure again (criteria 1 to 3).

## Documentation Sync

- `docs/release-notes/upcoming/`: a note.
- `docs/design.md`, "The web library and the workspace": the narrowest width.

## Verification

The measurements, in the implement round.
