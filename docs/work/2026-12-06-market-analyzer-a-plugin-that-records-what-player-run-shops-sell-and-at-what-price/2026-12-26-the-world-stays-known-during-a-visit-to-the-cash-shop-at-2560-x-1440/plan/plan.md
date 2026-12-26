# Plan

1. **The recogniser** (criteria 1, 2, 3, 8, 10). `leafpeek/builtin/cash_shop.py` with `shown(pixels) -> bool`, and `leafpeek/builtin/templates/cash-shop.png`: the four pieces from picture 105, in grey, side by side.
   Sizes, title bar and doubling come from `before_play._measured`, the comparison from `before_play.like`. `tests/cash_shop_screen.py` lays the cuts on noise; `tests/test_cash_shop.py` proves it.
2. **The rule** (4 to 7). `Whereabouts.see` gets `cash_shop: bool = False`. In play, within the 5 seconds, it moves the time from which they count (`_told_at`), and nothing else. `Engine._place` asks the recogniser in a whole picture at 2560 x 1440 without a
   status bar and without the book, while a world is known, and not in one sent again. Files: `leafpeek/engine/whereabouts.py`, `leafpeek/engine/loop.py`, `tests/test_whereabouts.py`.
3. **Made-up evenings** (9). `tests/whereabouts_sessions.py`: the Cash Shop is a moment of its own, and the game's size can change more than once, also in the shop. The same evenings go to the rule before this change, by leaving `cash_shop` out.
   A long run (20,000) by a script outside the repository, on this branch and on the code of 177d8cf4; a short one stays as a test.
4. **The recordings on this Mac** (8), by a script outside the repository.
5. **Records.** Delete `tasks/change-channel-windows.yaml` (its recording was made on 2026-12-26) and mend what names it as open.

6. **For the Windows computer** (11): `tools/measure_cash_shop.py`, with `tests/test_measure_cash_shop.py`.

## Documentation Sync

- `docs/design.md` 7.4 [Design-Decision]: the rule, the pieces, the numbers.
- `docs/compatibility.md` [Compatibility]: the row of the world at 2560 x 1440 on Windows, and the row that names the task.
- `docs/release-notes/upcoming/2026-12-26-the-world-stays-known-during-a-visit-to-the-cash-shop-at-2560-x-1440.md` [User-Visible].
- `docs/capabilities/reading/world-and-channel/`: its gaps.
- No other entry fires: no command, setting, plugin interface or display changes. `docs/plugins.md` line 214 speaks of the channel, which stays as it is.

## Verification

What the tests cannot check on this Mac: a whole real picture of the shop, and a login at 2560 x 1440. The Windows computer has both; the recogniser should be run over them there before the merge. The owner's visit is in the QA plan.
