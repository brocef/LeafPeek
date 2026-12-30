# Planted faults that the two played books notice

`leafpeek-dev faults` changes one number, limit or condition of the code at a time, in a copy, and asks a book whether any answer changes. On 29 December 2026 it did so with the books
`tracker-played.jsonl.gz` and `market-played.jsonl.gz`:

| Book | Code | Planted | Noticed | Not noticed | Never asked for |
|---|---|---|---|---|---|
| Tracker | all of `rust/tracker/src` | 707 | 594 | 111 | 2 |
| Market | `to_sell.rs`, `looks.rs`, `analyzer/to_sell.rs`, `analyzer/window_name.rs`, `analyzer/known.rs`, `store/unnamed.rs` | 211 | 164 | 47 | 0 |

The compiler refused 4 more in each. Again, from `rust/`:

```sh
cargo dev faults --package tracker --book played:tracker-played.jsonl.gz
cargo dev faults to_sell looks analyzer/to_sell analyzer/window_name analyzer/known store/unnamed --package market --book played:market-played.jsonl.gz
```

One of the 164 (`to_sell.rs` 137, `own.peek().is_some()`) was asked alone, with a scene that was added after the full run.

## Tracker: not noticed

102 of the 111 are those that `tests-tracker.md` lists under "Planted faults that change no answer": no message can show them. The 2 that nobody asks for (`tracker.rs` 84) are the clock of a folder in memory that is
replaced before it is used.

The book of single functions, `tracker.jsonl`, notices nine more. It hands the counting rule looks that the whole plugin never makes:

| Where | Why the whole plugin does not show it |
|---|---|
| `bag/compare.rs` 83, both conditions; `bag/look.rs` 218 and 242; `bag/counts.rs` 133 | They need two looks at the same moment. The plugin does not take in a picture that is not newer than the last |
| `bag/counts.rs` 127, `!whole.settled` | Until a look is settled, the first look is renewed with it |
| `bag/counts.rs` 46, both numbers | The count of a shortened name for itself, 0 or -1, is never drawn |
| `bag/look.rs` 118, `matches!(place, …)` | It only moves the time at which the whole tab was last seen |

## Market: not noticed

| Where | Why no answer changes |
|---|---|
| `to_sell.rs` 67, 68, 74: price 0, 1 a bundle, read at 0.0 | They only fill a check of which the price group is asked, and that asks for none of them |
| `to_sell.rs` 106, both conditions | An earlier value that the host keeps has `visible` false and an older time, so each half alone turns it away |
| `to_sell.rs` 117, `unwrap_or(0)` | A description always has the number behind its name |
| `to_sell.rs` 124, both conditions | A description beside the inventory also has the inventory's own word for it |
| `to_sell.rs` 137, equal lengths | The host makes all these pictures of one size |
| `to_sell.rs` 214, `>` or `>=` | Pictures exactly 0.6 seconds apart. Such a sum of fractions is not worth fixing in a rule |
| `to_sell.rs` 249, which slots the others are | The first picture of a drag replaces them before they are asked |
| `looks.rs` 89, 0.0 or 0.04 | Pictures closer together than 0.04 seconds, or a clock set back while no picture has a time |
| `looks.rs` 101, a shop of one's own name | The own shop has no BUY ITEM button, so the condition before it holds too |
| `looks.rs` 116, `server.is_some()` | The core keeps the server once it is known |
| `analyzer/to_sell.rs` 43, `place.is_some()` | Without a window nothing is drawn beside it |
| `analyzer/to_sell.rs` 73, 76, 78, 83 | A place moved by less than a tenth of a pixel, or text that fits exactly |
| `analyzer/to_sell.rs` 99, `CHOICES` | These lines ask for two of the four groups, so each way of showing them occurs more than once |
| `analyzer/window_name.rs` 110, 191 | Where the shop shows its seller, or did in this visit, the visit has the same name |
| `analyzer/window_name.rs` 187, `info.is_some()` | A window that was read also has a place |
| `analyzer/window_name.rs` 197, `!is_read` | The advice also waits until the name has long been unread, and the later of the two times decides |
| `analyzer/window_name.rs` 216, a step of 2 | It is only asked whether there was more than one |
| `store/unnamed.rs` 17, 0 records and rows | Of an item known only from shops without a name, nobody asks for them |
| `store/unnamed.rs` 53, 54, 77 | They decide what is worked out anew, not what comes of it |

## What the tool cannot plant

What a drawing follows is no number, limit or condition. Three faults were planted by hand in `analyzer/shop.rs`, and taken out again: labels that follow no row (two places), and a verdict that
does not follow its description. The book notices all three. At first it did not notice the last, since no evening had a verdict beside a description.

## The labels beside a row

`analyzer/labels.rs` is not one of the newer parts: `evenings` and the other older books of the market guard it, and `faults-market.md` has its list. The played book alone notices 65 of its 137 faults (counted before the last scenes were added),
so it does not stand in for those books.
