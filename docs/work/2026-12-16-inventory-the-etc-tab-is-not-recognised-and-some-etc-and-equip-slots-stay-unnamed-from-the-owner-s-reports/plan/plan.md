# Plan: the chosen tab is told while it flashes

The spec's one fix: `_tab` in `leafpeek/builtin/inventory.py` also takes the three flash pinks as the chosen tab, keeping the
"exactly one tab" rule, on the Mac's exact pixels and in a browser's near ones. Learning and the IDs follow with no change of
their own.

## Files this item touches

- `leafpeek/builtin/inventory.py` (changed)
- `tests/test_inventory.py` (changed)
- `tests/test_learning.py` (changed; added at implement, see below)
- `docs/design.md`, `docs/items.md` (changed, one sentence each)
- the capability record `leafpeek.capabilities/reading/inventory` in `docs/capabilities/` (changed, through `tcw capabilities set`)
- `docs/release-notes/upcoming/2026-12-16-inventory-the-etc-tab-is-not-recognised-and-some-etc-and-equip-slots-stay-unnamed-from-the-owner-s-reports.md` (new)

The Maplemas ham item, built at the same time in another worktree, changes `leafpeek/engine/learning.py` and
`tests/test_learning.py`; this item touches neither. Both items add a sentence to `docs/items.md` and `docs/design.md`, in
different paragraphs (this one in the Inventory reading of design.md and in "What LeafPeek learns while playing" of items.md).
Whichever merges second may need to resolve a nearby-line conflict there by keeping both sentences.

**Corrected at implement.** The plan said this item touches neither `learning.py` nor `tests/test_learning.py`. The fix made
`test_no_item_of_a_recording_is_learned_wrongly` fail: in `auto-session-20261204-105026` the chosen Use tab flashes from frame 401
to 461, so it is now read, and learning records the gold Greater tier scroll's picture (`405f01a9636901f0`, slot 27, framed and
uncovered), unnamed. That picture is shared by every Greater scroll and is missing from `pictures.json`, which is the subject of
`2026-12-14-learned-item-pictures-name-the-greater-scroll-s-picture-blackbull-s-deed-to-the-land-…`. The test now allows exactly
that picture, and only with no name. `learning.py` is still untouched.

No picture is committed. The tests use made pictures and the owner's recordings, which are skipped where they are absent.

## Steps

### 1. Tests that show the fault, then the fix

Steps 1a and 1b are one step: the suite passes only once both are in. Write 1a first and run it on today's code to see it fail.

#### 1a. Tests

In `tests/test_inventory.py`, below `test_a_name_of_two_categories_is_named_within_the_chosen_tab`, add the tests below. They
write the three pinks and the greys as literal colours, not through the constant step 1b adds, so they check that constant
too.

- **Made pictures, the Mac (criterion 4).** A helper `tabbed(colours)` that makes `window({})` and sets, for each tab name
  given, the one pixel `(50 + TAB_ROW, 100 + TABS[tab])` to its colour (other tabs keep the window's 240). Parametrised over
  the three pinks:
  - Etc at the pink gives `tab == "etc"`.
  - Equip at `CHOSEN` and Etc at each grey (201, 201, 201), (215, 215, 215), (237, 237, 237) gives `"equip"`.
  - Use and Etc both at the pink gives None.
- **Made pictures, a browser (criterion 5).** The same three cases, each set colour moved by 4 in each channel, alternating
  sign: `+4, -4, +4` and `-4, +4, -4`, clipped to 0..255, read with `analyse(pixels, [inventory.EXTENSION], browser=True)`.
  The window's title is exact, so it is found as before. Same expected tabs.
- **The owner's reports (criteria 1 and 2).** Marked `owner_data`, skipped unless the four folders
  `data.recording_path("report-item-20261216-1510NN")` exist. Each picture is `frames/000001.png`. `-151046` and `-151057` give
  `tab == "etc"`; `-151011` and `-151021` give `"equip"`. In `-151046`, slot 7 is `("Leaf", 24, 4000011)` as name, count, ID.
- **Learning in a flashing tab (criterion 3).** Marked `owner_data`, skipped without the two Etc reports. A `Learner` over
  `SeenItems(tmp_path)`, an **empty** learned-items folder in the test's temporary folder. For each look: `areas = {}`,
  `readings = analyse(pixels, [shop.EXTENSION, inventory.EXTENSION, descriptions.EXTENSION], areas)`, then
  `learner.complete(pixels, readings, areas)`. Three looks at `-151046` with `readings["descriptions"]` replaced by
  `Reading.none("not_open")`, then two looks at `-151057` unchanged. Slot 1 of the last inventory reading is named
  `Blue Snail Shell` with ID 4000002. Import `descriptions` from `leafpeek.builtin`, `Learner` from `leafpeek.engine.learning`,
  `Reading` from `leafpeek.extend`, `SeenItems` from `leafpeek.tables.seen`.

  This narrows the spec's "a copy of the owner's learned items" to an empty folder. The copy would make the test depend on
  what the owner learns later (once this fix ships, the owner's folder will name Blue Snail Shell by itself, and the test would
  pass without the fix). An empty folder was tried before writing this plan, with `_tab` made to answer "etc" when it found
  nothing: today's code leaves slot 1 unnamed, the patched one names it `Blue Snail Shell`, 4000002.

Checked: run on today's code, the pink cases and the report tests fail (tab None, Leaf's ID None, slot 1 unnamed), while
the grey, two-pink and Equip report cases pass.

#### 1b. The fix

In `leafpeek/builtin/inventory.py`:

- Beside `CHOSEN`, add `FLASHING = ((154, 132, 238), (179, 163, 242), (221, 214, 249))` with a comment: the chosen tab's colours
  while it flashes after a new item arrives in it, measured on `report-item-20261216-151046`, `-151057` and
  `auto-session-20261204-105026` (blue, green, red, as `CHOSEN`); an unchosen tab flashes in greys, which are none of these.
- In `_tab`, let `marks = {CHOSEN, *FLASHING}`. In a browser's pictures snap the row to `[CHOSEN, *FLASHING]` with `NEAR`.
  A tab is chosen when its pixel is in `marks`; the answer is that tab when exactly one is, otherwise None. Keep one body for
  both paths (the browser path only snaps the row first), rather than the two near-copies there today.
- The `Inventory.tab` comment ("None while the game changes it") stays true and is not changed.

Done when: every test from 1a passes, and so do `test_the_recorded_tabs`,
`test_a_name_of_two_categories_is_named_within_the_chosen_tab` and the browser tests in `tests/test_inventory.py`.

### 2. Whole checks

Run `.venv/bin/pytest` (all of it) and `.venv/bin/leafpeek check-rules leafpeek/`. Done when both pass (criterion 6).

### 3. Documentation Sync (one block, at the end)

Evaluated every entry:

- `docs/design.md` **[Design-Decision]** fires: in the Inventory reading (the bullet beginning "**Inventory** (when open)"),
  add that the chosen tab is told also while the game makes it flash after a new item arrives (three pinks besides its usual
  colour), and that zero or two such tabs still give none.
- `docs/items.md` **[Item-Pictures]** fires: in "What LeafPeek learns while playing", one sentence that a newly arrived item's
  slot has an orange frame while its tab flashes, so it is learned after the flashing ends; the other slots of a flashing tab
  are learned as usual.
- The capability `leafpeek.capabilities/reading/inventory` (criterion 7): with `tcw capabilities set`, add to the body
  "The chosen tab is told also while it flashes after a new item arrives in it." Gaps and status unchanged. Use the
  `capabilities-create` skill.
- `docs/release-notes/upcoming/<item folder name>.md` **[User-Visible]** fires: a `## Fixed` entry in plain words: the
  inventory's tab is now read while it flashes after you pick up a new item (it showed as unknown before, so items in that tab
  were not learned or named, and names several items share got no ID).
- Not firing: `README.md` (all three), `examples/`, `examples/web_page.py`, `docs/plugins.md`, `docs/displays.md`,
  `CONTRIBUTING.md`, `AGENTS.md`, `docs/recordings.md`, `docs/game-data.md`: no command, option, exported name, plugin or
  display interface, workflow, recording rule or table changes. `docs/compatibility.md`: no system, picture source, size,
  UI Size or reader limit changes; the Windows assumption in the spec's Risks is not a new compatibility mark.

Then run `tcw validate`. Done when it passes and each document says what the spec's Design section lists.

## Verification beyond the tests

- **Windows.** No Windows recording shows a flashing tab, so the colours there are assumed, as `CHOSEN` is. Not testable here.
- **A fourth flash colour.** If the game has a phase not seen in the recordings, that moment still reads None, as today. Only
  play shows it; the QA plan's Scenario 1 watches the Debugger's tab line through a whole flash.
- **Learning in play.** The QA plan's Scenario 2 checks a hovered item in a flashing tab is named in the running program.
