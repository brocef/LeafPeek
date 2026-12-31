# Implement, round 1

**Written afterwards,** on 30 December 2026, from the commits. The writer did not build the change. The item's stage was moved from request to implement only then, when the code was in `main` already.

Built on the branch `next-spot-prices`, joined into `next-round-five` by 230ad1469. In `main` since d94293e47.

## What was done

| Plan's step | Commit | What |
|---|---|---|
| 1 | f67d3e744, 4d2d205ac | The rule alone: `rust/market/src/spot_price.rs` |
| 2 | 7da70108b | A value needs 3 shops that are left after the leaving out (`prices.rs`) |
| 3, 4, 5, 6 | fc8dce9fa | Spot prices leave every figure, "spot?" on the overlay and on the page, and four played situations for the version in TypeScript |
| 6 | 0336e16df, f639b4611 | Planted faults (`rust/books/faults-played.md`) and the comment on the TypeScript version's item |
| Documents | 0336e16df | Below |
| after a review | d9dd13680 | Each wanted difference from Python's books is named with its place and value (`rust/dev/src/otherwise.jsonl`). Before, whole evenings and runs were left out of the comparison, and another fault could have hidden there |

## Test result

Run for this round, on 4d4361793 on a Mac:

- **Tests:** `cargo dev test picture reader market screen overlay web dev`: 723 passed, 0 failed, 11 left out.
- **The market's books:** `market`, `market-store`, `market-held`, `market-visits` and `market-together` agree. 319 differences in 5 cases of `market` and 441 in 9 of `market-store` are there on purpose, as the list names them. No commit of this item changed a book of Python's.
- **`market-played`:** 268 of 268 runs equal, with 16,965 messages.
- **With the rule taken out,** in a throwaway copy, the comparison with `market-played` fails. All four situations "spots: ..." are among the runs that differ.
- **The owner's records,** opened for reading only: 83 visits, 610 listings, 4 spot prices. They were counted by a small program written anew from the spec, not by LeafPeek's own code.
- **The cost,** as criterion 12 says, before (100c0e98c) and after in turns, eight rounds each: 0.72 to 0.79 ms for a call before, 0.72 to 0.75 ms after. Other programs ran on the computer meanwhile.

**From the record, not repeated:** `faults-played.md` has 17 faults planted in the rule, of which the played book notices 16, and 16 planted by hand where the rule is used, of which the tests notice 15. It gives the reason for each of the two others.

## What the plan and the spec got wrong

- **The number of pieces was part of the rule at first.** A sold row does not tell how many there were, so the rule would have changed its mind when a row sells. It looks at the price for one alone since 100c0e98c, before anything was built.
- **What a shop really sold before stays.** The first spec did not say so clearly. It does since the same commit.
- **Naming whole evenings as different was too coarse.** Spec section 9 was changed with d9dd13680.

## Not done

- **Nothing was tried in the game.** Whether a shop in the game really sold its spot, no test can say. The QA plan is in the item's comment.
- **The version in TypeScript** has to take the rule over. A comment on `2026-12-29-the-market-analyzer-is-written-with-the-plugin-kit` says what.
- **No list of exceptions.** The owner was asked and had not answered when the work went on (the handoff of 30 December 2026, 22:26 UTC, in the folder of `2026-12-30-players-run-leafpeek-in-the-browser-plugins-stand-apart-from-the-core-and-the-overlay-only-draws`).

## Records

- **Capability** `plugins/market-analyzer`: changed in 0336e16df, with the rule's limits among its gaps.
- **Taxonomy:** `spot-price` is new, `market-value` is changed, in the same commit.
- **The file `capabilities-start.yaml` holds these records as they are after the change,** since the item was moved to implement so late. It does not show the state before.
- **Documents changed:** `docs/design.md`, `docs/bundled-plugins.md`, `CONTRIBUTING.md` ("Answer books"), the release note.
