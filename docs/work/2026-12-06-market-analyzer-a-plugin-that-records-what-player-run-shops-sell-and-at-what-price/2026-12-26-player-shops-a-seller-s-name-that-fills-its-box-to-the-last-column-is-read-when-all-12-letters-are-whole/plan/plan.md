# Plan: a seller's name that fills its box to the last column

1. **Tests first**, in `tests/test_player_shop.py` and `tests/test_player_shop_browser.py`: criteria 1 to 6 and 8. Run them and see the new ones fail.
2. **The rule**, in `leafpeek/builtin/player_shop.py`: `_cut_alike` (for each letter, the wider ones that look like it when cut at the left or at the right) and `_may_be_cut` (whether another name gives the same ink). `_only` asks it in place of refusing the last column, and refuses a name with room for a letter out of sight at each end. The tests of step 1 pass.
3. **Sweeps with scripts outside the repository** (criteria 6, 7 and 9): random names of 1 to 12 letters, covers at the ends of the box before and after, and the stored pictures before and after, in counts only.

## Documentation Sync

- `docs/design.md` (Design-Decision): the player shop's paragraph in section 6.
- `docs/capabilities/reading/player-shops/description.md`: the 12 letters at an edge.
- `docs/release-notes/upcoming/` (User-Visible): one line under "Fixed".
- `docs/compatibility.md`: no trigger, since no limit of a system or of a browser changes.

## Verification

- Near tests, `tests/test_reader_in_browser.py` not skipped, `check-rules leafpeek/`, `tcw validate`.
- The owner's own picture of the shop is on the Windows computer. Reading it there is left to the Windows session.
