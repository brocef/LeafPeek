# Implement, round 2

Branch `next-plugin-books`, worktree `.claude/worktrees/plugin-books`. Not merged. It answers the first review, whose verdict was NOT DONE: four gaps let a wrong plugin pass.

`next-without-python-and-first-round` is merged in first. A plugin now gets only the values that it names, and the books show the messages as they are cut.

## The books

| Book in `rust/books/` | Runs | Messages | Bytes, packed | Bytes, unpacked |
|---|---|---|---|---|
| `tracker-played.jsonl.gz` | 491 | 19,744 | 948,712 | 18,558,341 |
| `market-played.jsonl.gz` | 264 | 16,547 | 2,525,258 | 34,519,286 |

Together 3.5 MB. The spec's limit is 4 MB now, and says why.

## The four gaps

1. **What no host sends.** An evening says only what a picture shows. The engine's own `GameState` and helpers make each state and event of it (`rust/dev/src/played/seen.rs`), so the world is never visible, and the channel only in the window "Change Channel". The test `every_state_is_one_that_the_core_makes` gives every state to a core once more and compares each value. The Tracker's 91 older runs are left out of it, since they are Python's.
2. **A session that cannot be saved, or not opened.** New runs of the Tracker: the notice, the next try after 10 seconds, Clear and Start with an unsaved session, and a kept session that is not written over. The market has one in which its database cannot be opened.
3. **Clicks that hit nothing.** `write-played` refuses a click, a search or a turned page whose id the last drawing does not have, unless the scene says that it is meant. A new run of the market uses the whole page.
4. **What only the older evenings held.** 222 of the 223 are in the market's book as messages of today, 70 of them with the database that they began with. One has a price of 2 to the power of 70, which no reader gives.

## The other points

- **The fault tool** took the `{` of an `if` for that of the `match` around it. It is mended, with a test, and the lines that it skipped are asked. The step that records which places are asked for is quicker too: it never ended with the larger book.
- **`faults-played.md`:** the false reason for `looks.rs` 101 is gone, since the book has the scene now. The reason for `to_sell.rs` 106 is corrected.
- **Another character:** the player sees that the inventory is asked for again, and what the first one threw down no longer counts. There is a run for it.
- **The form** says what counts as the same: values in JSON files, rows in the database, bytes in other files, and 1.0 is 1. The first line has the number of runs and messages, so a book that was cut off fails.
- **The kit's item** has a comment with the sentence about `laid` for its section 13.

## Faults

| Book | Planted | Noticed |
|---|---|---|
| Tracker, all of its code | 736 | 618 |
| Market, the six newer files | 211 | 166 |
| Market, the page, the analyzer and the labels | 269 | 161 |

The reasons for the first two are in `rust/books/faults-played.md`. The 31 faults that the review planted by hand are noticed, but for one: a default for a setting that the host always sends.

No fault was found in either plugin, and no plugin's behaviour was changed.

## Test result

The tests of `leafpeek-dev`'s program (163), of the repository (49), and of the packages for the market, the Tracker and the web page: all passed. Formatting, Clippy, the build for the browser, `check-rules` and `tcw validate` pass.

**Not run:** the whole of `cargo dev test`, which comes with the join, and anything on Windows.

## What the first round got wrong

- **Nobody was ever away** in the evenings written by hand. The pictures came 9 seconds apart, and after more than 5 seconds the wait begins anew. They come 4 seconds apart now.
- **Some runs of the counting rule began after their first look,** which no player can do. They begin with it now.

## What the books do not hold

- **"The newest records are not kept yet".** It needs another program that holds the database. The kit's spec gives such runs up in its section 13.
- **All faults of the page and the labels.** The older books guard them, above all `market-store`.

## Records

`capabilities.yaml` stays empty. Documents changed: this item's spec and plan, `rust/books/faults-played.md`.
