# Implement, round 1

Branch `gloves`, worktree `.claude/worktrees/gloves`. The change is 19636eb6d. `main` (899fc1236) is merged in with 0badaff7e.

## What was done

| Plan's step | What |
|---|---|
| 1 | The line "Gloves" in `rust/market/src/groups.rs` has Weapon Attack and Magic Attack, first in the line. Four tests beside it |
| 2 | 496 differences from Python's books are named in `rust/dev/src/otherwise.jsonl`, in 12 cases, with the reason. The comparison of `market-visits` reads that list now |
| 3 | The played book has a new evening, "gloves: each attack has prices of its own", and was written anew |
| 4 | `docs/design.md`, `docs/bundled-plugins.md`, `rust/books/faults-played.md`, the release note |

## What a player sees change

- **Beside a shop's row,** gloves are compared only with gloves of the same attack. In the new evening three pairs, alike but for their attack, have the values 20,100, 3.00M and 500K. Until 3 shops sold such a pair, its row has its name and the few prices: `10 attack, 0 left`, `3.00M, 2 shops sold 3.00M`.
- **An item's details:** "Prices by stats" has a line for each attack that was seen, and "Or change one number" a row for each attack. The table shows 10 lines at most, as before, and gloves fill it sooner: in one made-up evening of the books they have 37 groups in place of 14.
- **Beside the window "To sell"** stand the values of gloves with the same attack.
- **No change:** `clean, average`, the list of items, `hover to check`, "Cost to make" and `leafpeek price`. The last two ask for no price group.

## The answers that differ

| Book | Differences | Cases |
|---|---|---|
| `market` | 270 | 7 evenings |
| `market-store` | 224 | 4 runs |
| `market-visits` | 2 | 1 |

- They are gloves' names, their prices, the places of what stands behind a longer name, the lines of "Prices by stats", and the groups themselves.
- Two answers of 700,000 letters together are named by a checksum. A script compared them: with the attacks taken out, both sides have the same pieces in the same groups.
- `market-played`, which is not Python's: the same 7 evenings changed, and one was added.
- No Python book was changed.

## Test result

- **Whole run before the merge:** 1,767 passed, 0 failed, 25 left out.
- **After the merge:** `cargo dev test market dev`: 497 passed, 0 failed, 7 left out. All 41 comparisons of answer books agree.
- **`npm run test:browser` after the merge:** 185 passed, 0 failed, 5 left out. Three of these needed the plugin kit to be built, and passed once it was. The other two cannot run: WebKit's program takes no certificate of a test's own.
- fmt, clippy, `check-rules`, the build for wasm32-unknown-unknown and `tcw validate` are clean.
- **Planted faults:** with the old list, or with either attack taken out, two of the four tests fail. With Accuracy added, the third fails. The played book notices each attack taken out, and Accuracy added. The fourth test looks at the equipment table: no gloves have an attack of their own.

## What the plan and the spec got wrong

- **The order in the line** is not in the request, which names "the stats of all armor, and these two". Attack stands first, since `crit 1, 4 attack` can be misread. No price depends on it.
- **The checksum** was not planned. Without it the list would have grown by 700,000 letters.

## Not done

- Nothing was tried in the game or on Windows.
- The whole Rust run was not repeated after the merge.

## Records

The capability and the term `price-group` did not change: both speak of "primary stats" without the list.
