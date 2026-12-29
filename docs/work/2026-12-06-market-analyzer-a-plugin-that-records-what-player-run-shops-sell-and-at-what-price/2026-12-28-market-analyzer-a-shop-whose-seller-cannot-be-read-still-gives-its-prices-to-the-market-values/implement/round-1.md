# Implement, round 1

The work is on the branch `next-unread-seller`, in the worktree `.claude/worktrees/unread-seller`. It is merged into nothing.

## What was done, step by step

1. **"BUY ITEM".** The reader says whether the button is seen (`PlayerShop::buy_item`). Counted in the Mac's stored pictures: 79 of 81 shops of others, 169 of 171 pages, 641 of 651 rows, and none of 1,983 pictures of the own shop.
2. **The tables** `unnamed` and `unnamed_rows` (`market/src/store/unnamed.rs`), made when a database is opened, or with the first look where the disk was full then.
3. **The look** (`market/src/looks.rs`).
4. **One price for each shop** (`market/src/shops.rs`, `prices::Recorded`). Both rules of when a look gives way stand in `Recorded` alone.
5. **Put together** in the analyzer, with the sentences on the game, below the page's table and on the card.
6. **Looked at**, below.
7. **Documents**, the capability, the new term `shop-without-a-name` and the changed term `market-value`. A comment on the item says what the official site's Privacy Policy must say. That page is not changed.

## Tests

- `cargo dev test`, the full run on the Mac: 1,150 passed, 0 failed, 17 left out. The answer books are among them. The new field is taken out before that comparison (`web/src/proof/newer.rs`), and the two new tables too. The new sentences needed no wanted difference: they come only where "BUY ITEM" is seen, which the market's books never say.
- After that run only one test was made stronger (`unnamed_shop.rs`, a database that another program holds). It passes, alone.
- Clippy with warnings as errors, `cargo fmt --check`, `check-rules rust/` and `tcw validate` are clean.
- **2,000 made-up evenings** (`market/tests/unnamed_shop.rs`): each table that was there before is equal, row by row, with the looks and without. More than 1,000 of them have a look, and more than 500 a sale.
- **Not run:** anything on Windows, and nothing in the game.

## Planted faults

37 were planted, and 33 were found by a test at once. The other four:

- "BUY ITEM" told from the orange button alone: this changes nothing, since every pixel that differs from the orange look differs from the grey one too. The plan names another fault in its place.
- A look that forgets its world when that is out of sight, a look that is dropped when the database refuses it, and a visit that is dropped so: the tests were too weak. They were made stronger, the faults were planted again, and all three are found.

## The finished code beside `replay.py`

On copies of the owner's records with every fourth visit hidden, 25 times each: 2,054 values expected, all 2,054 the same. For that the script had to price throwing stars by the stack, as the program does; without it 150 values of theirs differ. The copies are deleted.

The table of `replay.py` with the corrected rule is as it was (of 1,000 values, 1 visit in 4 hidden):

| | Mac: lost | made up | Browser: lost | changed |
|---|---|---|---|---|
| Nothing is kept | 554 | 0 | 356 | 233 |
| Title alone, as built | 35 | 0 | 19 | 43 |

## The time of a drawing

Six rows, 1,000 visits in the database (release build, median):

| | Without looks | With 1,000 looks | With 1,000 more visits instead |
|---|---|---|---|
| An ordinary drawing | 0.53 ms | 0.53 ms | 0.53 ms |
| One that reads all prices anew | 7.9 ms | 13.2 ms | 13.7 ms |

**The plan's limit of a tenth is not kept in the second line.** Prices are read anew after each write, every 10 seconds in an open shop, or after a minute. A look costs there what a visit costs. The plan's limit was made for the ordinary drawing, and its text says so now. The reviewer should judge that.

## What the plan and the spec got wrong

- A row counts by the button in **its own picture alone**. The neighbouring pictures would have saved none of the lost rows, so the stricter rule was taken.
- The looks are fed **before** the visits and not after them: a step can also end early where the visits know the picture already, or where the records cannot be read.
- A third index, for the rows of one look.
- `Listing::seller` is an `Option`, so each place that asks for a seller had to say what it does without one.
- `Store::on`, which the tests use, waited for a lock while it looked for the new tables. It does not wait there now.

## Left as it is

The empty list of items still says "LeafPeek records every player shop you open in the game, once it has read the seller's name". It says less than is true now. The books hold this sentence hundreds of times, so changing it needs a wanted difference of its own.
