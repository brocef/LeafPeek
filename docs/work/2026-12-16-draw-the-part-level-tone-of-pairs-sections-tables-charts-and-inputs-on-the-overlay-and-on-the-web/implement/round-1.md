# Implement round 1

Branch `part-tone`, worktree `.claude/worktrees/part-tone`, code up to commit 43108cca. There is no earlier rejection to answer. The work
is steps 3 to 7 of the plan and its Documentation Sync; steps 1 and 2 were on main already.

## What was done

- **Step 3, the signs.** `tests/ui_parts/tones.json` holds each tone's sign and spoken word. `sign_of` on the overlay and `Sign` on
  the web page are both tested against it. `Heading` (web) draws a title in the tone after its sign.
- **Step 4, the overlay.** Pairs, sections, tables and charts show the sign once and their heading, or the pairs' values, in the tone.
  `_column_widths` takes the column titles as pieces, so the sign counts in the first column's width.
- **Step 5, the web page.** The same for `Pairs`, `Section`, `Table` and `Chart`.
- **Step 6, the input.** The sign before the field, the border in the tone, and the word as the field's description.
- **Step 7.** The made-up plugin `tests/plugins/part_tones`, and the built app in a commit of its own.

## Tests seen to fail first

- Step 3: both tests, as neither name existed.
- Step 4: 15 tests (12 for tones, 3 for widths). The test of parts with no tone passed from the start, as planned: its values were
  written down from the code before the change.
- Step 4, the sign's own line: 2 tests fail with that rule switched off.
- Step 5: 30 tests. The 7 tests of the HTML with no tone first ran without the HTML; it was then copied from what the unchanged code gave.
- Step 6: 12 tests. "Sends what was typed" passed from the start and guards what an input did before.
- Step 7: the plugin's test, as there was no plugin.
- The progress bar's gap: 1 test.

## Test results

- `pytest` on test_overlay_layout, test_ui_parts_kit, test_ui_parts_display, test_ui_parts_host, test_look, test_built_app,
  test_web_page and test_python_version: 829 passed, 1 skipped (it needs Windows).
- The timing tests of test_overlay_layout and test_web_page: 1 passed, 2 skipped (they need Windows).
- `npm test`: 480 passed in the library, 6 in the local app; type checks and import check passed. `npm run check:next`: passed.
- `check-rules leafpeek/`: no forbidden names. `tcw validate`: 0 errors.
- Criterion 13: `git diff --stat main` over leafpeek/platform, leafpeek/look, the two readers and the dependency lists is empty.
- The full suite was not run; the orchestrator runs it.

## What the plan or spec got wrong

- **Many columns.** The spec gave the sign a line of its own only where a table has no title and no column titles. With twelve columns, a
  measure with wide letters and "remembered", the sign pushed the last column out of the card. It gets its own line there too.
- **A very wide value in pairs** would have been drawn over the sign. In toned pairs the value now leaves room for the sign and "…".
- **The space after the sign** must stand outside it on the web page, or a button's name reads "warningPotions".
- **Criterion 9's remark** about columns wider than the card no longer holds, since main narrows them. The spec says so now.

## Added to the plan

On the web page the mark of a toned progress bar touched its label. It did so before this item; one line of CSS puts a gap there.

## Records and documents

- Capability `apps/connect`: reworded. No taxonomy term changed.
- Changed: `docs/plugins.md`, `docs/design.md`, `docs/look.md`, a release note for plugin authors, and the item's spec and plan.
- Not fired: `README.md`, `docs/displays.md` (no message changed), `docs/compatibility.md`, `examples/`, and the rest.

## Found, not changed

On the overlay, in pairs with **no** tone, a value wider than the card is drawn over its label's "…". It was so before this item, and
criterion 8 asks that parts with no tone stay as they are.

## Not checked

The game itself, Windows, and a real screen reader.
