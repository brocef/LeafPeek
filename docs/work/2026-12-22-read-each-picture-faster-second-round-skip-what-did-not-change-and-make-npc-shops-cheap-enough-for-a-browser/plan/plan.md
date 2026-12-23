# Plan: read each picture faster, second round

Each step is a commit with its tests first and its measured gain in the message. The tests of the files touched pass after each.

0. **The repair** (done, ecf590b7): `leafpeek/engine/find.py`, `tests/test_find.py`.
1. **The hand's search.** `leafpeek/builtin/pointer.py`. Tests: `tests/test_pointer_hand.py` and its neighbours; the old search, copied into a test, gives the same placements on made-up areas with hands, text and noise.
2. **The memory.** New `leafpeek/engine/kept.py`; `leafpeek/extend.py` (`_frame`), `leafpeek/engine/analysis.py`, `leafpeek/engine/loop.py`. New `tests/test_kept.py` (criterion 4). No step is marked yet.
3. **Slots and the hand** are marked: `leafpeek/builtin/inventory.py`, `pointer.py`.
4. **NPC shop rows:** `leafpeek/builtin/shop.py`. A row is cut out with all it is told from, put onto the game's colours, read, and marked.
5. **Player shop rows:** `leafpeek/builtin/player_shop.py`, in the same way. The seller stays outside.
6. **The minimap's title:** `leafpeek/builtin/minimap.py`. Built, measured alone, and taken out again: it gained nothing.
7. **Descriptions' search:** `leafpeek/builtin/descriptions.py`.
8. **The interface's size:** `leafpeek/engine/analysis.py`, `leafpeek/builtin/status_bar.py`.
9. **Less work in the browser, for the raised goal 2** (added in the implement stage): one look-up for all finders (`leafpeek/engine/find.py`), colour rules that test the channels first
   (`leafpeek/engine/colours.py`), the dot's corners (`descriptions.py`), counts (`leafpeek/builtin/slots.py`).
10. **The proof** (criteria 1 to 3) with scripts outside the repository, then the times (criterion 5).

Steps 1, 7 and 8 need no memory; 3 to 6 need step 2. The riskiest, 4 and 5, come after the checking memory exists.

## Documentation Sync

- `docs/design.md` **[Design-Decision]**: 6.2 (the size, the hand, the descriptions' search), 6.4 ("Every reader runs on every pass").
- No other entry fires: no command, setting, exported name or supported setup changes.

## Verification

- The scripts and results of step 10 are named in `implement/round-1.md`. They hold checksums and numbers only.
- Windows: the orchestrator's run there before the merge, above all the hand's tests.
