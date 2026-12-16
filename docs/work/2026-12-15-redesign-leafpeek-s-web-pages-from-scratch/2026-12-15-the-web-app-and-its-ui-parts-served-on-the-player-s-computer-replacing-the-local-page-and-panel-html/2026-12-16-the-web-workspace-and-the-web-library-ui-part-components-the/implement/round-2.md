# Implement round 2: the four accepted findings of review round 1

This round answers `review/round-1.md` (rejected, judging round 1). It fixes its four accepted findings and nothing else.
The work is on branch `worktree-agent-ab0261360ab64632f`, in the worktree `.claude/worktrees/agent-ab0261360ab64632f`. It is
not merged. Only files under `web/` and this item's records changed.

Every new test below was run and seen to fail before its fix, with the failure noted.

## What was done

### 1. A kept sort no longer crashes when the next view has fewer columns

- **Cause.** `Table` used the player's chosen sort whenever there was one. `sortRows` then read a cell past the end of each row,
  and `sortKey` threw on `undefined`.
- **Fix.** `usableSort` in `table-order.ts` uses the chosen sort only while its column is one of the table's columns, and
  otherwise the sort the plugin sent, the same rule `Chart` uses for its chosen range. The reader already pads every row to
  the column count and drops a sent sort outside the columns, so `sortRows` itself needs no change.
- **Test.** `table.test.tsx`, "drops a chosen sort whose column the next view no longer has, instead of failing": a 3-column
  table sorted by "C", then the same table with 2 columns. Before the fix it failed with
  `TypeError: Cannot read properties of undefined (reading 'number')`.

### 2. Tones on a stat, a table row, progress and chips are drawn

How the overlay does it (`leafpeek/host/overlay_layout.py`, `_stats`, line 633) is
`tone_of(value.get("tone", stat.get("tone", "neutral")), …)`: the value's tone wins and the stat's tone is used without one.
The web reader turns a missing value tone into `neutral`, so the web rule is "the part's tone when the value's tone is
neutral". That is the same drawing for everything the kit sends: the kit writes a value's tone only when it is not the
default. The overlay draws neither a row's tone nor a progress tone (its bar is always Lantern) and does not draw chips at
all, so for those the web follows the spec's rule that every toned row and chip shows its mark beside its colour.

- **Stat.** `inPartTone` (new, in `tone.ts`) gives a neutral value the part's tone. `Stat` draws its value through it, so the
  figure gets the stat's colour and mark; a value with its own tone keeps it, and `mark: "none"` still hides the mark.
- **Table row.** Each cell with no tone of its own is drawn in the row's tone through `inPartTone(cell, row.tone, false)`.
  `false` keeps the row's mark off each cell, and the row draws its mark once, before its first cell (`lp-row-mark`). A
  cell's own up, down or none mark is kept. Before this, each cell's `lp-tone-neutral` class overrode the row's colour.
- **Progress.** The tone's mark is drawn before the label. `Progress` became a client component (it reads `LookContext`, as
  `Notice` and `Chips` do); the compiled test checks its `"use client"` line is kept.
- **Chips.** The group already drew its mark. The chips' own Lichen text and Bark edge hid the group's colour. In a group
  whose tone is not neutral, each chip's text, edge and check mark now take the group's colour (`styles.css`). The chosen chip
  is still told apart by its check mark, `aria-pressed` and its background.

**Tests.** These need real colours, so a new helper `withStyles()` (in `test/helpers.tsx`) puts `look.css` and `styles.css`
into the test's document; jsdom's `getComputedStyle` then resolves `var()`, `inherit` and `currentColor`, which a short check
confirmed first. `test/setup.ts` takes the styles out after each test. `toneColour()` reads a colour's value from `look.css`,
so no colour is written in a test.

- `simple.test.tsx`, "draws a stat in its own tone and mark when its value's tone is neutral, and in the value's tone
  otherwise": failed with `expected '12' to be '✓12'`.
- `simple.test.tsx`, "draws toned progress with its tone's mark beside the label": failed with
  `expected 'Potions10%' to be '!Potions10%'`.
- `table.test.tsx`, "draws its cells in the row's tone with the tone's mark once, unless a cell has a tone of its own":
  failed with the cell drawn in Neutral, `rgb(236, 231, 216)`, not Bad, `rgb(255, 122, 102)`.
- `controls.test.tsx`, "draws every chip of a toned group in the group's tone, after the group's mark": failed with the chip
  drawn in Lichen, `rgb(168, 179, 165)`, not Good.

### 3. Later never asks past the total

- **Cause.** Later was enabled by the rows sent, but stepped by the most rows ever seen. After a 50-row page, a view of
  `{offset: 0, total: 20}` with 10 rows sent offset 50.
- **Fix.** `laterOffset(offset, shown)` is now `offset` plus the rows sent: one page on for a full page, and the first row not
  yet shown when the page or the total shrank. It cannot pass `total`, because Later is enabled only while `offset` plus the
  rows sent is below it. `hasLater` also disables Later for a page with no rows, which would otherwise ask for the same offset
  again. Earlier still steps back by the largest page seen, as the spec says.
- **Tests.** `table.test.tsx`, "never asks Later for an offset past the total after the total shrinks" (failed: it sent
  offset 50, not 10) and "disables Later when a page arrives with no rows" (failed: Later was enabled). The unit test in
  `table-order.test.ts` now checks `laterOffset(0, 10)` is 10.

### 4. A chart reference beyond `clip` is drawn at the edge

- **Cause.** The value axis is cut to the clip, but references were placed by their true value, so one beyond the clip was
  drawn outside the plot (at y = −1014 in the test).
- **Fix.** It is drawn at the edge it passed, as a point beyond the clip is: `beyondClip` and `clippedValue`, now in
  `chart-geometry.ts`, are shared by points and references. Its name gets ▲ or ▼, and hover (an SVG `title`) shows its name
  and true value. A clamped line was chosen over leaving it out, so the player still sees that the level exists.
- **Test.** `chart.test.tsx`, "draws a reference line beyond clip at the edge, with ▲ or ▼ by its name and its true value on
  hover": failed with `expected '-1014.6666666666665' to be '12'`.

## Test results (run just now, 2026-12-16)

- `npm test` at the worktree's root (nvm's Node v24.17.0): 16 files, 251 tests passed (243 before this round, plus 8 new);
  the type check passed; exit 0.
- `npm run check:next`: exit 0.
- `.venv/bin/pytest tests/test_web_library.py tests/test_look.py`: 95 passed. No file outside `web/` and this item's records
  changed, so the full Python suite was not run, as the orchestrator's brief allows.
- `leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## What the plan or spec got wrong

- **The spec's Later rule could ask past the total.** "Later sends `offset` plus the page size", with the page size the most
  rows seen, assumed pages never shrink. The spec now says Later sends `offset` plus the rows sent, and is disabled for a page
  with no rows; the change is marked in the spec's "Tables" section. Earlier is unchanged.
- **The spec did not say how a part's tone meets its values' tones.** "Every toned value, row, chart series and chip shows its
  mark" left open what a stat or row does with neutral values inside it. Round 1 drew nothing; this round uses the overlay's
  stat rule for stats and rows. The spec's wording was not changed, because the rule follows from the overlay it already
  names.
- **Not fixed here, for the orchestrator to judge:** `pairs`, `section`, `table` (as a whole), `chart` (as a whole) and
  `input` also take a part-level `tone` in the kit's schema, and the library still draws none of them. Review round 1 did not
  name them, and the overlay draws none of them either, so this round leaves them as they are rather than widen it.

## Records changed

- The spec's "Tables" paragraph (the Later rule), as above.
- Taxonomy and capabilities: none; `capabilities.yaml` declares none for this item.
- Documentation entries: none fire. Nothing served changes (child 3 serves the library), so no release note; no design
  decision outside this item's spec changed.

## Rejections answered

- `review/round-1.md`: accepted findings 1 (kept sort), 2 (tones on a stat, a table row, progress and chips), 3 (Later past
  the end) and 4 (reference lines beyond `clip`).
