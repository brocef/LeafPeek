# Implement round 3: item icons on the web page, steps 6 and 7 of 10

**This round covers steps 6 and 7 of the plan,** with their documents. With steps 1 to 5 (round 2) the web page is whole and can be merged.

- **Left:** 8 to 10, the overlay. It shows names alone until then and asks for no icon.
- Branch `item-icons`, worktree `.claude/worktrees/item-icons`. It answers no rejection.

## What was done

1. **The web library** reads a cell's `item` and the view's `icons`. The case of a given `item` is now in `tests/ui_parts/display.json`, which both readers pass.
2. **Tables** keep a place of 36 pixels in every row of a column with items, before the marks and the name, and draw the icon in it once it is ready.
3. **Asking** (`parts/icons.tsx`): what one drawing lacks goes in one message, each ID once, and again after a lost connection or once `icons` is `null` no
   longer. A closed detail or a folded section asks for nothing.
4. **The credit** stands under LeafPeek's own settings.
5. **The test plugin** `tests/plugins/item_table`: 10 items, in every way that a cell can name one.

## Criteria

- **Met, with tests:** 15, and the web halves of 5, 13 and 17. 22 is now whole. 15's row heights were measured in a browser (below), since the tests' page
  lays nothing out.
- **19 to 21:** steps 8 and 9.

## Tests, run just now

- `npm test`: **505 and 6 passed,** with the type checks and the import check. `npm run check:next` built.
- The Python tests of the UI parts, host, host process, web page, built app, item icons, look, run, settings and guards, `-n 2`: **1375 passed, 2
  skipped.** Their timing tests in one process passed too.
- `check-rules leafpeek/`: no forbidden names. `tcw validate`: 0 errors. The full suite was not run.
- The new tests were seen failing first. Then 21 rules of the new code were broken one at a time, and each was noticed.

## Looked at

The test plugin in a real host, in Playwright's Chromium without a window, at 700 and 1200 pixels. A server on this computer gave icons kept from the
earlier work; nothing was downloaded.

- **Nothing moved:** the place and size of every row, cell, name and icon place were the same before and after the icons came, at both widths.
- A row of one line is 45 pixels high, and 29 with icons off or without items.
- Only the 8 items shown were asked for. The other 2 were asked for when the row and the section were opened.
- Off showed names alone, and on again brought the icons back.

## What the plan or spec got wrong

Both are changed.

- **`part-tone` is merged,** so nothing waits for it.
- **A row is 45 pixels high,** not 47.
- **A folded section's parts are in the page,** only hidden, so its tables would have asked. They ask when it is opened.
- **Folding did not hide anything:** the stylesheet overrode `hidden`, on `main` too. Found by looking; fixed in a commit of its own with a test, since "only
  what is shown" depends on it.
- **An icon larger than 36 pixels** is made to fit; the spec said only "its own size".
- **`Value.tsx` did not have to change:** the place stands before the value.
- **The credit** is left out on a host without icons.

## Known limits

- Turning icons off and on again between two views (0.2 seconds apart) goes unseen by the page. Icons still waiting then come after the page is opened again.

## Records

- `host/item-icons` stays `Partial`, now only for the overlay. `tools/plugins-web-page` says that tables show icons. `apps/overlay` waits for step 9.
- Documents: `docs/design.md`, `docs/displays.md`, `docs/plugins.md`, `docs/look.md`, the release note. The README needed nothing new.
- `AGENTS.md` was changed by the orchestrator, in commit b856db1d, and not in this round.
