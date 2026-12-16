# Plan: a card takes the room above an area in the middle of its column, at fewer lines

Spec: `spec/spec.md` in this item. All code is in `leafpeek/host/overlay_layout.py`; all tests in
`tests/test_overlay_layout.py`. Tests run on the numbers given in the spec's criteria, on a clock the test moves; no sleeps.

A prototype of steps 1 and 2 (the spec review's copy, with the column hold fix; not committed) gave the spec's numbers and
passed the existing overlay and host tests. Implement writes its own code; the prototype only shows the rule is reachable in
a small change.

Revised after spec review round 1: the notices and the dock are no longer changed (step 1), the room above always ends at
the column's end, `force` or not (step 2), and criterion 12 is new.

## Step 1: move past the thing that is left soonest (criterion 10)

The sweep fix first: it is small, step 2 builds on it, and no existing test should change its outcome (the prototype, which
included it, passed them all).

- `_fit` (`:1264-1269`): when the card meets something, gather everything it meets and move below the one that ends highest
  (smallest bottom), plus the gap. Not the first in the obstacles list.
- The notices (`_free`) and the dock are left as they are: for a box of fixed size the order cannot skip a place that keeps
  the gap (spec, "Moving past two things at once").
- Test: the card case from the spec (areas at 200-210 and 550-560, a card of 30 + 30 u a line); both list orders give y 218
  and 10 lines. `main` fails it when the lower area is listed first.

Done when the new test passes and `.venv/bin/pytest tests/test_overlay_layout.py` passes.

## Step 2: the room above what the card meets, and the held fewest-lines height (criteria 1 to 9, 11, 12)

- **The held fewest-lines height.** In `place`, once per picture for each default-placed card that is not folded, keep its
  fewest-lines height under its own key in `self.heights` (for example `(name, "least")`, with fewest lines =
  `max(min(units, FEWEST_LINES), 1)`, as `_fit` computes it at `:1251`). Keep it before `_search`, so `_fit` reads it with
  `see`.
- **`_forget_open`** (`:1144`) also forgets that key, so a folded card (by the player or for want of room) is judged by its
  lines now when it opens.
- **`_fit`**, when the rectangle meets something (after step 1's change):
  - for a card that is not folded, take the highest top among the things met (the smallest y). If it lies below the card's
    top, the room above ends 8 u (`sizes.gap`) above it, or at the column's end if that comes first going down (the smaller
    y). This end counts with `force` too, both for whether the card fits and for how many lines it shows; `force` still
    passes the column's end only on a place where the card meets nothing, as today.
  - when the held fewest-lines height fits in that room, return the place at `y` with the most lines whose heights **now**
    (`card.height(cap)`, not `see`) fit, never fewer than its fewest. An open "N more" is handled as on a free place
    (`:1271-1274`): opened down to the first thing under it.
  - otherwise move below, as in step 1.
- Leave `place`'s cut-back of a held height (`:1124-1125`) as it is: it is what draws the card at its height now above the
  area (criterion 4's "170, not its held 310").
- Tests for criteria 1 to 9, each named for what it shows, with the spec's numbers. Use the existing helpers
  (`NARROW`, `_fourteen`, `_band`, `_run`, `_tenths`) where they fit; criterion 2 and 6 need a 300 x 1000 picture.
- **Criterion 8**: assert the open card's lines and height equal the closed card's (7 lines, 170 tall), not only its bottom.
- **Criterion 11**: update the docstring of `test_with_every_built_in_plugin_on_nothing_covers_what_is_read` with the time it
  checks: at 1 s, only the Debugger is folded at 150% at 1280 x 720 and 1024 x 768, and both cards at 1366 x 768 (there the
  long plugin's card opens at about 3.5 s, as on `main`). Assert that the long plugin's card is open at 150% at the two
  smaller sizes.
- **Criterion 12**: a test in the 150% test's setup at 1280 x 720 and 100% text size, the clock moved every 0.1 s from 0 to
  4 s: each card's place changes at most once, and the Debugger's bottom never passes its column's end. Check by hand once
  that it fails when `force` skips the column's end in the room-above branch.
- Update the docstrings of `_fit` and `Layout` to say the room above what a card meets counts.

Done when `.venv/bin/pytest tests/test_overlay_layout.py` passes, and each new test for criteria 1, 2 and 4 to 9 fails with
`_fit`'s room-above branch taken out (checked by hand once, as the layout reviews did). Criteria 3 and 12 guard the other
side and pass on `main`.

## Step 3: Documentation Sync

Each documentation entry checked:

- **`docs/design.md` [Design-Decision]**: fires. In 12.8's "Keep-out areas" paragraph (line 1846), add: a card shows fewer
  lines, never fewer than 4, to stay above a read area or another item in the middle of its column, rather than going below it.
  Also record the difference from the column's end: above an area a card shortens in place, judged by its lines' heights
  now; at the column's end it is judged by its held height and folds for 3 s when the room shrinks. And that "N more" above
  an area shows no more lines. In section 19, add a dated line (2026-12-16) under the layout's review entries: review round
  2's finding 4 decided in favour of the room above, with the reason (fewer moves when areas come and go), and the trade it
  makes (a short card above an area rather than the whole card below it or in an empty next column).
- **The parent layout item's spec**, `Placement` ("Each card in order") and `Cards` ("Height"): add a dated note, in the form
  the earlier review notes use: *This item, 2026-12-16:* the room above something met in the column counts as a place,
  judged by the fewest-lines height held and the lines' heights now, and always ending at the column's end; the column's end
  itself keeps its rule; and a card moves past the thing it meets that ends highest. The
  spec is the record the layout's QA reads.
- **`docs/plugins.md` [Public-Plugin-API]**: fires, since its overlay paragraph (line 5) tells authors how cards are placed.
  After "a card with no free place is folded to its title", add that a card shows fewer lines to stay above something in the
  middle of its column.
- **`docs/release-notes/upcoming/2026-12-15-a-card-could-fit-above-an-area-in-the-middle-of-its-column-at-fewer-lines-but-the-line-cap-only-looks-at-the.md`
  [User-Visible]**: fires. The layout itself is not released yet, so no player has seen the old behaviour; write it so it
  reads correctly next to the layout's own "New" entry. Under `## Changed`, for example: "When a window such as the
  inventory covers the middle of the left side, the card above it shows fewer lines and stays in place, rather than moving
  below the window." (This is its own item's file, as the README asks.)
- **Capability `apps/overlay`** (declared changed): add the sentence to its player paragraph with `tcw capabilities set`,
  following the `capabilities-create` skill. Its Gaps line stays.
- Not fired: README.md (no new feature, setting or command; its overlay text does not describe placement), the CLI and
  engine entries, `examples/`, `docs/displays.md` (no host message changes), CONTRIBUTING.md, AGENTS.md, `docs/recordings.md`,
  `docs/game-data.md`, `docs/items.md`, and `docs/compatibility.md` (no system, picture source, window size or reader limit
  changes).

Done when each fired entry is changed and `tcw validate` reports no errors.

## Step 4: checks

- `.venv/bin/pytest` (the whole suite).
- `.venv/bin/leafpeek check-rules leafpeek/` exits 0.
- `tcw validate` reports no errors.

## Verification (what the tests cannot check)

- **Whether the trade is right for the player**: a shorter card above a window versus the whole card below it. The owner
  judges it at qa, by the QA plan's scenarios on the Mac with the game open. This is a feature change to the overlay, so the
  item stops at qa for the owner.
- **How it looks when the inventory is dragged slowly across the column**: the tests move areas in steps; the steady areas'
  0.5 s and 3 s rules are already tested, but the feel of the card shortening while a window is dragged is seen only in play.
- **How it looks when a LeafPeek card is dragged slowly up the column**: dragged cards are not steadied, so the card above
  shortens line by line and then jumps below. Seen only in play (QA plan).
