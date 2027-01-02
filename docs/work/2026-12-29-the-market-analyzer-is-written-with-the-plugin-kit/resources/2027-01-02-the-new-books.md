# The new books, as step 1 wrote them

## What is in them

| Book | Runs | Messages, steps or questions | Bytes |
|---|---|---|---|
| `market-played.jsonl.gz` | 283 | 18,298 messages | 2,728,185 |
| `market-refused.jsonl.gz` | 36 | 2,446 messages | 478,506 |
| `market-visits-now.jsonl.gz` | 664 | 35,401 answers of steps, 374 steps that only set something, 1,532 questions to functions | 1,683,223 |
| `market-store-now.jsonl.gz` | – | 477 answers that are others than in `market-store` | 98,348 |

Together 5.0 MB, of which 2.6 MB take the place of the old `market-played`.

## The two clocks

Rust does not mix them up. Every evening, every step and every function was played with one clock and with two, and each time in an answer or a row went with its own clock. Nothing else changed.

**Which place goes with which clock is written down,** and compared whole: `rust/dev/src/market_now/tests/places.rs` and `rust/dev/src/played/tests/places.rs`. Both also name each number that looks like a date and stays, with the reason. Most are prices. One is a time: when a piece in `pieces_sold` was read. That function gets no clock, and only asks which piece was read before which.

**What these lists cannot show:** a time that is forgotten where every run counts from 1 or 100. There it looks like a price or a count.

Times in the runs of `market-visits-now`:

| Runs of | both clocks | only the computer's | only LeafPeek's | none |
|---|---|---|---|---|
| `visits` | 254 | 44 | 0 | 0 |
| `checks` | 0 | 70 | 0 | 0 |
| `hovers` | 0 | 0 | 154 | 0 |
| `under` | 16 | 0 | 93 | 1 |
| `listed` | 0 | 0 | 0 | 32 |
| functions, each question by itself | 0 | 365 | 0 | 1,167 |

**In `under`** the step `speaks against` hands over a check. Its two dates are the computer's, though the run's own times are LeafPeek's. The plan's table has that only under "wherever one stands".

## Planted faults

| Fault | Noticed by |
|---|---|
| `clocks.rs`: `read_at` forgotten | 5 tests, among them `every_state_is_one_that_the_core_makes` and `with_two_clocks_nothing_changes_but_the_times` |
| `clocks.rs`: the dates of the database forgotten | 3 tests, among them `the_dates_of_a_laid_database_go_with_the_computer_s_clock` |
| `market_now.rs`: `own` not moved | `each_kind_of_time_is_moved_so_often` |
| `market_now.rs`: the visits of `dates` not moved | the same, and `with_two_clocks_nothing_changes_but_the_times` |
| `market_now.rs`: all times of `under` on the computer's clock; `dates` not moved at all; `clocks.rs`: `counted.opened` taken for no date | `with_two_clocks_nothing_changes_but_the_times`, each of them. Before it had its written lists it noticed none of the three |
| `analyzer.rs`: now in place of the picture's time | `market-played`: 2 evenings. **No older book notices it,** the old `market-played` included |
| `analyzer.rs`: the state's time in place of now | `market-played`: 252 of 283 evenings, `market-refused`: all 36. The old `market-played` does not notice it; `market` and `market-held` do in one evening each |

## What only the given-up books show

**`market`, 223 evenings.** 222 are in `market-played` under "before: …". The other has a price of 2 to the power of 70, which no reader gives. What it is about, that a visit which cannot be stored holds up no other, is in `market-refused`.

**`market-held`, 58 evenings:**

| Evenings | Where they are |
|---|---|
| 0 and 2 to 45 | in `market-played`: the same evenings without the lock |
| 1, 1002 to 1005, 1010 | in `market-refused` |
| 1001, 1006 to 1009, 1011, 1012 | nowhere: evenings by chance, whose point is the lock. It needs two programs |

**`market-together`, 30 evenings.** What one plugin can meet too is now an evening "started again: …" in `rust/dev/src/played/market/started_again.rs`:

| Evenings | Kept in |
|---|---|
| a shop stocked before the start makes no sale (2) | three evenings: seen open, seen open after the program had gone, button covered |
| a part that begins after the other one closed finds no sale of it again; an opening that the other sees later is the same one (3) | three evenings in which the shop had sold something: at once, after the program had gone, after 2 hours |
| a second opening is one of its own | stocked and opened once more |
| a record just begun is not taken for an empty shop (2) | just opened, and no row read yet |
| a stack, and throwing stars, sold before a late look at another page (2) | two evenings with a second page |
| a database of the version before goes on | on the records of the first LeafPeek, whose tables lack all that came later |
| a lock at the start (3), two LeafPeeks and a lock (3) | nowhere: needs two programs |
| a visit is not compared with one that began after it (2), two LeafPeeks look into one shop (6), hovered by chance (5) | nowhere: needs two programs |

## Where the plan was wrong, or was not followed

- **30 refused evenings by chance took 0.86 MB,** not 0.3. So only evenings of at most 75 messages were taken, in which a visit is written after the refusal as well.
- **Some old evenings had settings that no host sends,** such as 60 days to look back on, where plugin.yaml allows 30. The kit refuses them. They have the nearest allowed value now, and 16 drawings in 10 evenings are others by it. One of them asked whether more than 30 days count for equipment, which no player can choose: 30 always count there.
- **`market-store.jsonl.gz` cannot be read with `JSON.parse`:** line 5,386 has `Infinity`, and 6 lines have whole numbers that JavaScript rounds. `market-book.ts` reads both rightly.
- **`--into` takes a folder,** since `write-played` writes two books.
- **The evenings with a new start** have a file of their own, and are not in `situations.rs`.

## Seen on the way

**Throwing stars on the second page of the own shop.** When a set of them sells, no sale is recorded while LeafPeek goes on watching. It is recorded once the shop is seen anew, with the time of then. A stack of another item in the same place is recorded at
once. Rust does so today, and the book has it. Whether it is meant so is not settled.
