# Implement round 3 (23 December 2026): a checked piece keeps its name in the player's own shop

Branch `sold-only`, worktree `.claude/worktrees/sold-only`, from 9603ea4d. Not merged. It answers no rejection: the orchestrator saw the fault in the pictures of round 2.

## What was wrong

A price group's name, such as `DEX 7, acc 5, 7 left`, says which kind of piece a price is for. In the player's own shop it went as soon as a listed value was known. So the row read `-` `880K, market listed 1.00M, 12d ago`, and nothing said what the 1.00M was for. The sold row lacked the name too.

## What was decided

This replaces the first point of "Decided while building" in round 2.

- **Wherever no sold value is known, a checked piece's name stands in the percent's place,** in the own shop as in another player's, and first on a sold row.
- **`-` stands there only when there is no name to show:** for items that need no hover, for a name of different items, and with `show_checks` off.
- **Rows with a sold value did not change.**

## The labels in the own shop

| The row | Before | Now |
|---|---|---|
| DEX 7, for sale, size 1 | `-` `880K, market listed 1.00M, 12d ago` | `DEX 7, 7 left` `880K, market listed 1.00M` |
| DEX 7, sold, size 1 | `880K, market listed 1.00M, 12d ago` | `DEX 7, 7 left` `880K, market listed 1.00M` |
| DEX 7, for sale, size 1.5 | `-` `market listed 1.00M` | `DEX 7, 7 left` `listed 1.00M` |
| DEX 7, sold, size 1.5 | `880K, market listed 1.00M` | the same |
| clean, average, for sale, size 1 | `-` `12,000` | `clean, average` `12,000` |
| clean, average, sold, size 1 | `12,000` | `clean, average` `12,000` |
| clean, average, for sale, size 1.5 | `-` `sold -, listed 15,000` | `sold -, listed 15,000` |

Below the clean, average rows at size 1 stands `market sold -, listed 15,000, 3d ago`, as before.

## What gives way

- **The order is the one the spec of the price groups has:** the age, the row's own price, the name's long form, the name, and last the prices. So at size 1 the age goes and the name is short.
- **One step is new:** where both values share one line with the name, `sold -` goes before the name. The name in the percent's place already says that no sold value is known.
- **A sold row at size 1.5 has no room for the name,** since "market" must stay there. Its price stays, as the order says.
- **Where the name has no room, `-` does not come back,** as in another player's shop.

## Tests

- 15 cases failed on the old code. The case of a sold row at size 1.5 passed there too, since that row does not change. One test for a narrow window came later; it fails when its rule is broken.
- Each of 7 rules was broken once in a copy, and tests failed each time.
- The test files that have to do with the plugin, with `tests/test_same_drawings.py`: 3,729 passed, 99 skipped. The plugin's timing test: 1 passed. `check-rules`: nothing found. `tcw validate`: 0 errors.
- The full suite was not run here.
- `tests/data/market-drawings.json` was made anew and came out the same: it holds no checked piece.

## What the spec got wrong

Both specs gave the own shop `-` beside a listed value. Their tables and criteria now say the name.

## Records changed

No capability or term: their words hold. Also the README, `docs/design.md` (12.5), two release notes and the description of `show_checks`. `docs/plugins.md` does not state the rule.

## Not checked

The running game, Windows and its own text.
