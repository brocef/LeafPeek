# Implement round 1

Branch `wide-seller-name`, worktree `.claude/worktrees/wide-seller-name`, from `main` at `014e94bc`.

## What was done

1. **Tests first.** They failed on the old rule, and pass now.
2. **The rule** (`_only`, `_may_be_cut` and `_cut_alike` in `leafpeek/builtin/player_shop.py`). A name of 12 letters or digits that begins where the game centres it may fill its box to the last column. It is refused when a name with a wider first and last letter, centred and cut off at the box, gives the same picture.
3. **A gap closed.** A name of 10 letters or fewer with advance 83 is no longer read. With a letter out of sight at each end it would look the same.
4. **The letter f** is stored with an empty last column, which can stand just past the box. The seller's ink is now matched with one empty column more, so names that end in f are read too.

## What stays unread

| Of the 12-letter names that are whole and end in the last column | Windows | Mac |
|---|---|---|
| All | 0.11% | 0.11% |
| Ending in l or I | 1.06% | 1.27% |
| Ending in n | 2.16% | 2.68% |
| Ending in r | 1.33% | 0.79% |
| Ending in v | 1.54% | 2.26% |
| Ending in any other letter | none | none |

These are shares of all possible names, each letter and digit counted as equally likely. All of the unread ones begin with l, I or v.

Also unread: names of 11 letters or fewer that reach an edge, names that lose ink at an end (every name of advance 88 or more), and names with something over them.

## Measured

- **Random names of 1 to 12 letters, exact pictures** (about 339,000, both letter sets): no other name. The old rule gave another name 98 times, always the 10 letters inside a longer name.
- **Through a browser** (about 47,000, both kinds of Chrome, four starts): no other name; the old rule gave 20. Of names of advance 85 to 87, about 75% are read, against 42% before; the rest lose ink or are among the refused.
- **Covers at the ends of the box** (about 122,000, on names of advance 85 to 90): another name 4 times, and 5 times with the old rule. The 4 were all in simulated pictures that are not lined up. The old rule read one of them wrongly as well, and left the other 3 unread. Such a cover adds or hides a part of one letter, as a white bar beside a "c" that makes a "q", and can do so to any name.
- **The 8,504 stored pictures**: every seller reads as before. None is lost, none reads as another name, and none is newly read, since no stored picture on this Mac has such a name.
- **Time**: at most 0.3 ms for the names with the most wider forms.

## What the plan or spec got wrong

- The spec first left the 10-letter case out, as the item of 23 December did. That item said it matters only if the game cuts names off. The name of 26 December shows that the game centres names past the box, so it was taken in, and the spec and plan were changed.
- The letter f was in neither.
- An old test also cut wide names off at the right alone, drawn from column 0. The name of 26 December begins at column -1, so the game does not draw them so, and that half of the test was taken out.

## Not settled

- That a name has at most 12 letters is still found in no source. The 65 sellers in the owner's record have 4 to 12.
- The owner's picture of the shop is on the Windows computer and was not read here.
- Older than this item: the box's own blue over just the last column of a "q" leaves a "c".

## Tests

- The 120 test files that name the player's shop, the Market Analyzer, gain messages or the documents: 10,220 passed, 94 skipped.
- `tests/test_reader_in_browser.py` compared the browser's reading with the desktop's. One test in it was skipped, since the web library is not built in this worktree.
- `check-rules leafpeek/`: no forbidden names. `tcw validate`: 0 errors.
- Not run: the full suite, and Windows.

## Records

`docs/capabilities/reading/player-shops`, `docs/design.md` section 6, and a release note. `docs/compatibility.md` needs no change, since no limit of a system or of a browser changed.
