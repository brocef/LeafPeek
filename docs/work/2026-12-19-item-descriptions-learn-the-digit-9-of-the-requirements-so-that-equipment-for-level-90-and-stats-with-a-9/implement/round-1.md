# Implement, round 1

The 9 is in `leafpeek/builtin/templates/requirements.json`. The reader did not change.

- **Seen:** 11 times, one shape to the pixel, on at least 5 different items. White (requirement met): 4 times, on Green Sonata and Blue China Pants. Red (not met): 7 times, on Ivory Shouldermail, Blue Calas, Blade of Harmony and items whose name does not read.
- **Grey (not needed): no 9 seen.** Grey rows showed only 0 (672 times). The set holds one shape per digit and no colour, as for the other nine, so a grey 9 would be read too. The orchestrator asked that a colour not seen stay unread; that would need a special case in the reader, which is not built. Theirs to decide in review.
- **Before and after** on the pictures on the Windows computer (169 of player shops and the debug pictures), 1026 requirements: seven 90s and four 95s are new; no other requirement changed, and none is unread now.
- **Descriptions:** 22 of 51 different boxes read in full (19 before), 19 of them with their name (16 before). The new ones are Green Sonata, Ivory Shouldermail and Blue China Pants. Their expected values were typed from the pictures by eye before the reader gave them.
- **No mix-up:** no digit is another one with pixels hidden (a new test, over all ten).
- **The request's "stats with a 9":** the stat values and the changes had their 9 already.
- **Not checked here:** the Mac's recordings, and whether one shows a 9.

## Checks

- Without the 9, 5 tests fail. With it, the related test files: 2469 passed, 213 skipped.
- `check-rules leafpeek/`: exit 0. `tcw validate`: only the known errors about `capabilities-start.yaml`.
- Not run: the full suite, since the game is open.
