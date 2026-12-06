# Implement, round 1

## What was done, by plan step

0. **Baseline.** `before.jsonl` (6,545 lines, every value of every recorded frame, code of 8a32561) was written during
   spec, outside the repository.
1. **The flag.** `leafpeek/extend.py` has a context variable and `from_browser()`. `analyse(..., browser=False)` sets it
   for the length of one call and resets it in `finally`. `ReadArea.browser` carries it. `Engine(browser=)`,
   `Host(browser=)` and `leafpeek host-process --browser` pass it down. Tests: inside and outside `analyse`, on another
   thread at the same time, after a reader raises; the engine's areas, the host and the argument parsing.
2. **Stored item pictures.** `tools/learn_pictures.py` keeps the first 32 × 32 picture of each fingerprint and writes it
   to `leafpeek/tables/item-pictures/<fingerprint>.png` when the fingerprint is in the table: 98 pictures, from the three
   recordings. `pictures.json` is unchanged. `pyproject.toml` ships the PNGs. Test: 98 pictures, each named by its own
   fingerprint, each in the table.
3. **Near colours.** `leafpeek/engine/colours.py`: `snapped`, `brightness`, `near`, with tests.
4. **The simulation.** `tests/browser_like.py` option `smooth`; `tests/test_browser_like.py` checks it against Chrome's
   own per-item numbers.
5. **Inventory.** Only when `from_browser()`: the tab from the snapped row; the mesos snapped to black and white; empty
   slots within 8 of their grey; counts by brightness (digits above 150, outline below 60) with the row's fill colour
   deciding whether part of another digit shows; the hand's pixels snapped to its colours; items named by the nearest
   kept picture (`items.nearest`), only when no exact fingerprint matched, and not when the hand covers the compared part.
6. **Finding windows.** `Finder.near`: a colour-range check on one or two points, then all points within 40, then a
   squared-difference score on the places left. The shop's coin and the inventory's title fall back to it in a browser.
   `analyse` now finds the status bar first in a tall picture, and when it is found only in the halved picture, looks for
   the other panels only there.
7. **Shop.** The window is snapped to the shop's colours within 12; ink is brightness below 100; a row is read only when
   every other pixel is beside ink or within 24 of a background colour; the recharge button is checked two columns in
   from its black edge.
8. **Learning.** `complete()` returns the readings unchanged when an area has `browser=True`. Test included.
9. **The browser check.** Passes `browser=True`; lists the tab, filled slots, how many were left unnamed, the named items
   with counts (runs collapsed as "x2"), and the shop's rows with prices. Tests included.
10. **Tests over the owner's data.** `tests/test_browser_recordings.py`: the nine Chrome pictures read to the exact values
    of criterion 1; six recorded frames, each with a window open, put through `browser_like` at all four block starts,
    read as the frame itself. Skipped without the data folder.
11. **The Mac unchanged.** `after.jsonl` from the current code is byte for byte the same as `before.jsonl` (6,545 lines;
    `cmp` reports no difference).
12–16. **Documents.** `docs/design.md` ("Near copies from a browser", the inventory and learning paragraphs, section 12.6,
    question 13); `docs/items.md` (the kept pictures, the five items without one, the accepted limit); `docs/displays.md`
    (`--browser`); the five capability records; the epic's findings file.

## Test results, run just now

- `.venv/bin/pytest -q`: 731 passed, 4 skipped.
- `.venv/bin/leafpeek check-rules leafpeek/`: exit 0.
- `tcw validate`: 0 errors, 0 warnings.
- Red first: with a pytest plugin that forces the flag off inside `analyse`, 36 of the new tests fail (inventory, shop,
  browser check, recordings, extension); with the flag working, all pass. One sample frame (`sweatbottom-shop` 000010)
  had no window open and passed either way; it was replaced by 000020, and the test now asserts that its frame has a
  window open.
- Criterion 2, all frames with a window open (1,060 frames, 7,281 shop rows, 28,560 slots, each put through
  `browser_like` at a block start chosen per frame): no name, count, shop row, price, tab or mesos read differently. Extra
  readings in the browser copy that the exact reading leaves out: 61 slots named, 39 counts, one tab (frame 596, Deco,
  where the pointer covers part of the tab; checked by eye, right).
- Criterion 7: with both windows painted over on the nine Chrome pictures, 8.7 to 9.1 ms per frame without the flag and
  13.1 to 13.3 ms with it, so 4.2 to 4.5 ms more (coin search 1.9 ms, title search 2.7 ms). Within 5 ms, with little room.

## What the plan or spec got wrong

- **The title needs its tolerant search.** The plan dropped it because Chrome's nine pictures had the title's black and
  white exactly; the simulation's noise breaks the exact search, so it was kept.
- **Half-size search was replaced.** The plan's search at half size found the wrong place and took 17 ms; the colour-range
  check on one or two points replaced it.
- **Shop text by brightness, not by colour.** Ink edges blend into the blue of a chosen row, so colour snapping lost
  chosen rows. The ink is told by brightness, and the "every pixel is known" rule became "beside ink or near a
  background".
- **`analyse` had to find the status bar first.** Otherwise every panel was searched in the full 2560 × 1440 picture
  before halving, which cost more than the whole budget.
- **The hand check is by snapping, not by brightness.** Brightness took item art for the hand.
- **The rule for naming changed.** The plan's fixed limits (nearest at most 20, second at least 30) left thin items
  (Forked Dagger, 21 off in the simulation) unnamed. Now: nearest at most 30, and the second at least 15 more than it. The
  smallest gap between two kept pictures other than the twins is 34, so no measured item is named as another.
- **A slot the mouse covers a little can be named in a browser** where the Mac leaves it unnamed (6 slots in the 107
  sampled frames, 61 in all frames, never a different name). Refusing at a smaller hand count lost hundreds of correct
  names to noise. This was not in the spec; the design and `docs/items.md` now say so, and the test allows it only where
  the exact reading names nothing.
- **The recharge button** came through the simulation with its first column blended into the black edge; checked two
  columns in.
- **Criterion 8's test form.** The test checks the simulation against Chrome's measured numbers per item (within 2), not
  only the range 5 to 20.
- **The cost of criterion 7 is higher than estimated**, 4.2 to 4.5 ms against about 2 ms during planning, once the title
  search was restored.

## Records changed

`capabilities.yaml` declares them: `reading/inventory`, `reading/shops`, `reading/learned-items`, `tools/items`,
`tools/browser-check`. Each was checked against the standing records; none contradicts another.

## Documentation Sync

`CLAUDE.md` has no Documentation Sync section. The design is kept up to date as CLAUDE.md asks (above). No whole frames
were added; `tests/fixtures/pointer-hand.png` is the pointer's hand alone, cut from one slot.

## Rejections answered

None; this is the first round.
