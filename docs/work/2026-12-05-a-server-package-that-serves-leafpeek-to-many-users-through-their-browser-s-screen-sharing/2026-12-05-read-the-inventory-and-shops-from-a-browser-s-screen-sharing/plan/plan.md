# Plan: read the inventory and shops from a browser's screen sharing

Every step ends with `.venv/bin/pytest` passing. Criterion numbers are the spec's.

## Steps

0. **Baseline (criterion 3), before any code changes.** Done during spec: every value of every frame in
   `~/LeafPeekData/recordings` (6,545 frames), read with the code of commit 8a32561, in the session's scratch folder as
   `before.jsonl`, written by `baseline.py` there. Done when the file has 6,545 lines.

1. **The flag, with no change in behaviour.**
   - `leafpeek/extend.py`: `from_browser() -> bool`, reading a `contextvars.ContextVar` (default `False`); a docstring
     warning that cached functions must not depend on it unless it is in their key.
   - `leafpeek/engine/analysis.py`: `analyse(..., browser: bool = False)` sets the variable at its start and resets it
     with its token in a `finally`; `ReadArea.browser: bool = False`, filled from it.
   - `leafpeek/engine/loop.py`: `Engine(..., browser: bool = False)`, passed to `analyse`.
   - `leafpeek/host/host.py`: `Host(..., browser: bool = False)`, passed to `Engine`.
   - `leafpeek/host/process.py`: option `--browser`, passed to `Host`.
   - `leafpeek/tools/browser_check.py`: `analyse(..., browser=True)`.
   - Tests: `tests/test_extension.py` (`from_browser()` is `False` outside `analyse`, `True` inside a reader when
     asked for, `False` on another thread during the call, and reset after an exception in a reader);
     `tests/test_host_process.py` (started with `--browser`, its engine's areas have `browser` true).
   Done: those tests pass; every other test is unchanged.

2. **Stored item pictures (criterion 5).**
   - `tools/learn_pictures.py`: whenever it adds or confirms a fingerprint, it writes the 32 × 32 picture to
     `leafpeek/tables/item-pictures/<fingerprint>.png` if not there yet.
   - Run it on `sweatbottom-shop`, `own-shop-open` and `auto-session-20261204-105026`. `leafpeek/tables/pictures.json`
     must not change (checked with `git diff`); if it does, the change is undone and reported, not kept.
   - `tests/test_items.py`: every stored picture's fingerprint equals its file name and is in `pictures.json`; there
     are 98.
   Done: 98 pictures, the test passes, `pictures.json` unchanged.

3. **Near colours.** `leafpeek/engine/colours.py` (new): `snapped(area, colours, limit)`, nearest colour wins, a tie
   keeps the pixel. Tests in `tests/test_colours.py`: nearest wins where two are within the limit (`SELECTED[0]` and
   `BUTTON_COLOURS[0]`); a tie keeps the pixel; pixels beyond the limit are kept; no size assumed.

4. **A harder simulation (criterion 8).** `tests/browser_like.py`: option `smooth`, colour upsampled by linear
   interpolation from the 2 × 2 block averages instead of repeated, brightness noise of up to 2 steps.
   `tests/test_browser_like.py`: the 13 items of the Chrome inventory, from the stored pictures, doubled and put
   through it at each block start, then halved, differ from their true pictures by 5 to 20 pixels over 32. If the
   first form gives fewer than 5, the spread is widened (a three-tap filter instead of two) until it reaches the range;
   the form chosen is written in the implement round.

5. **Inventory for browser pictures (criteria 1, 2, 4).** Only when `from_browser()`:
   - `leafpeek/builtin/slots.py`: `is_empty` within 8 of the grey; `count` by brightness: digit inside bright,
     outline dark, with `_partly_hidden` and the hand check also by brightness. Limits set from the Chrome pictures and
     the simulation, written as constants with the measurements beside them.
   - `leafpeek/tables/items.py`: `nearest(slot) -> str | None` over the stored pictures, pixels over 32 in the
     fingerprint's area, named when the nearest has at most 20 and the second nearest at least 30; pictures loaded once.
   - `leafpeek/builtin/inventory.py`: the tab on the snapped area; the mesos area snapped to black and white; slots
     named by exact fingerprint first, then `nearest`.
   - Tests in `tests/test_inventory.py`: a generated inventory of stored pictures, with counts drawn from the count
     templates, put through `browser_like(smooth=True)`, is read in full; Fire Boar's Tooth is left unnamed; a count
     with the next digit under the hand (cut from a frame of `auto-session-20261204-105026` and kept as a small
     fixture under `tests/fixtures/`, only the hand's pixels) is refused; with the flag off, a picture 1 away from the
     grey is not empty (the exact rule alone decides).
   Done: those tests pass.

6. **Finding windows tolerantly (criterion 7).** `leafpeek/engine/find.py`: `Finder.near(pixels, limit)`, which
   searches the picture and template shrunk by half with `cv2.matchTemplate`, then scores the best five places at full
   size, and returns the best if its mean squared difference per value is under `limit`. `ShopWindow.locate` and
   `InventoryWindow.locate` use it when the exact search finds nothing and `from_browser()` is true. The limits are set
   between the right place and the next (coin 40.9 against 1,836 in Chrome). Tests in `tests/test_shop.py` and
   `tests/test_inventory.py`: found in a simulated browser picture; a picture with the coin covered by the hand reads
   `not_open`; with the flag off, not found. Speed: measured on the nine Chrome pictures with both windows painted over
   in grey; at most 5 ms added per frame, written in the round. If more, the five places become three and the search
   runs at a third of the size; if still more, the item returns to spec.

7. **Shop for browser pictures (criteria 1, 2, 4).** `leafpeek/builtin/shop.py`: the reader snaps its window with its
   colours (limit 12) when `from_browser()`, then reads as today; the mesos area as in step 5. `_text` keeps its cache:
   it is given ink, which no longer depends on the flag. Tests in `tests/test_shop.py`: a generated shop from the
   templates through `browser_like(smooth=True)` is read; a price with the hand over it gives a row of `None`, never
   another price.

8. **Learning (criterion 4).** `leafpeek/engine/learning.py`: `complete()` returns the readings unchanged and records
   nothing when any area is from a browser. Test in `tests/test_learning.py`.

9. **The browser check (criterion 6).** `leafpeek/tools/browser_check.py`: in each picture's readings and the
   summary, the named items with counts, the number of filled slots left unnamed, and the shop's rows with prices.
   Test in `tests/test_browser_check.py`.

10. **Tests over the owner's data (criteria 1, 2), skipped without it.** `tests/test_browser_recordings.py`: the nine
    Chrome pictures give exactly the values of criterion 1; frames from the three recordings, prepared as criterion 2
    says, give the exact frame's inventory and shop readings except unnamed items. These read pictures from
    `~/LeafPeekData` and write nothing to the repository.

11. **The Mac unchanged (criterion 3).** Read every recording again with `baseline.py` into `after.jsonl` and compare
    line by line: every value identical in all 6,545 frames. The result goes in the implement round.

## Documentation Sync

CLAUDE.md declares no documentation entries; its standing rule is to keep `docs/design.md` up to date when a decision
changes. Fired by this change, done after step 11:

12. `docs/design.md`: the inventory paragraph (pictures now stored; near naming in browser pictures; the twin limit),
    the extension interface (`from_browser()`, the cache warning), the browser pictures paragraph (inventory and shops
    read at double size), `ReadArea.browser`.
13. `docs/items.md`: "The pictures of items" says pictures are kept beside fingerprints, why (the owner's choice of
    2026-12-06, for browser pictures), and the twin limit; step 2's tool writes them.
14. `docs/displays.md`: host-process's `--browser` option, and that the server must pass it for browser players.
15. Capability records: `reading/inventory`, `reading/shops`, `reading/learned-items`, `tools/items`,
    `tools/browser-check`, as in `capabilities.yaml`.
16. The epic's `spec/browser-capture-findings.md`: a line on the inventory and shops after this change.

## Verification the tests cannot do

- The QA plan's live runs (a fresh inventory and a different shop in Chrome; the pointer over a count and a price).
- Criterion 3 and the speed in step 6 are measured by scripts outside the test suite; their results go in the round.

## Self-review

Criteria 1 (steps 5, 7, 10), 2 (10), 3 (0, 11), 4 (1, 5, 6, 7, 8), 5 (2, 13), 6 (9), 7 (6), 8 (4), 9 (every step).
No blockers: the sibling items on normal size and on doubled blocks wait for this one, not the reverse.
