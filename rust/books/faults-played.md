# Planted faults that the two played books notice

`leafpeek-dev faults` changes one number, limit or condition of the code at a time, in a copy, and asks a book whether any answer changes. On 29 December 2026 it did so with the books
`tracker-played.jsonl.gz` and `market-played.jsonl.gz`:

| Book | Code | Planted | Noticed | Not noticed | Never asked for |
|---|---|---|---|---|---|
| Tracker | all of `rust/tracker/src` | 736 | 618 | 116 | 2 |
| Market | `to_sell.rs`, `looks.rs`, `analyzer/to_sell.rs`, `analyzer/window_name.rs`, `analyzer/known.rs`, `store/unnamed.rs` | 211 | 166 | 45 | 0 |
| Market | `page.rs`, `analyzer.rs`, `analyzer/labels.rs` | 269 | 161 | 95 | 13 |

The compiler refused 4 more in the first two and 14 in the third. Again, from `rust/`:

```sh
cargo dev faults --package tracker --book played:tracker-played.jsonl.gz
cargo dev faults to_sell looks analyzer/to_sell analyzer/window_name analyzer/known store/unnamed --package market --book played:market-played.jsonl.gz
cargo dev faults page analyzer analyzer/labels --package market --book played:market-played.jsonl.gz
```

## Tracker: not noticed

102 of the 116 are those that `tests-tracker.md` lists under "Planted faults that change no answer": no message can show them. The 2 that nobody asks for (`tracker.rs` 84) are the clock of a folder in memory that is
replaced before it is used.

The book of single functions, `tracker.jsonl`, notices nine more. It hands the counting rule looks that the whole plugin never makes:

| Where | Why the whole plugin does not show it |
|---|---|
| `bag/compare.rs` 83, both conditions; `bag/look.rs` 218 and 242; `bag/counts.rs` 133 | They need two looks at the same moment. The plugin does not take in a picture that is not newer than the last |
| `bag/counts.rs` 127, `!whole.settled` | Until a look is settled, the first look is renewed with it |
| `bag/counts.rs` 46, both numbers | The count of a shortened name for itself, 0 or -1, is never drawn |
| `bag/look.rs` 118, `matches!(place, …)` | It only moves the time at which the whole tab was last seen |

**The other five are in `tracker.rs`.** The tool passed over these lines until its mistake with `match if … {} else {} {` was mended, so `tests-tracker.md` does not have them:

| Where | Why no answer changes |
|---|---|
| `tracker.rs` 326, both conditions | Without a session there is nothing to count. After End the gains are refused by their time, and what the plugin asks for is drawn only while a session runs |
| `tracker.rs` 369, the 2 minutes without the setting | The host always sends both settings |
| `tracker.rs` 401, `!self.ended` | End also pauses, so a session that has ended does not run |

## Market: not noticed

These are the 45 in the newer files. The other three files are below.

| Where | Why no answer changes |
|---|---|
| `to_sell.rs` 67, 68, 74: price 0, 1 a bundle, read at 0.0 | They only fill a check of which the price group is asked, and that asks for none of them |
| `to_sell.rs` 106, `value.visible` | A value that is not visible also has an older time. The other way round it is not so: a part that a browser left out keeps `visible`, and the book has that |
| `to_sell.rs` 117, `unwrap_or(0)` | A description always has the number behind its name |
| `to_sell.rs` 124, both conditions | A description beside the inventory also has the inventory's own word for it |
| `to_sell.rs` 137, equal lengths | The host makes all these pictures of one size |
| `to_sell.rs` 214, `>` or `>=` | Pictures exactly 0.6 seconds apart. Such a sum of fractions is not worth fixing in a rule |
| `to_sell.rs` 249, which slots the others are | The first picture of a drag replaces them before they are asked |
| `looks.rs` 89, 0.0 or 0.04 | Pictures closer together than 0.04 seconds, or a clock set back while no picture has a time |
| `looks.rs` 124, channel 0 | The game's channels are 1 to 40 |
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

## The page and the labels

`page.rs`, `analyzer.rs` and `analyzer/labels.rs` are not newer parts. The older books of the market guard them, and `faults-market.md` has their list. The played book alone notices 98 of the 137 faults in
`labels.rs` and 63 of the 132 in the two others. So it does not stand in for `market-store`, which asks the page's functions one by one.

## The faults of the first review

A review planted 31 faults of its own by hand, such as a click on a row that does nothing, or an unsaved session that Clear drops. It found four gaps with them. The books as they are now notice all but one: the 2
minutes for a setting that the host never leaves out (above).

## The prices of shops that sell their spot (2026-12-30)

`leafpeek-dev faults spot_price --package market` plants 17 faults in the rule. The played book notices 16. The other lets endless prices through: no picture gives one, and a test beside the rule has it.

With the whole rule taken out, 8 of the 268 runs differ: the four situations "spots: …" and four evenings.

16 more were planted by hand where the rule is used, and asked of the tests of `leafpeek-market`. They notice 15. The other takes `!spot` out of the condition for "-" in `analyzer/shop.rs`: at no text size tried, from 1 to 6, does "-" find room where "spot?" has none.

## Both attacks of gloves (2026-12-31)

Three faults were planted by hand in the line "Gloves" of `groups.rs`:

| Planted | Runs that differ, of 272 |
|---|---|
| Weapon Attack taken out | 8: the situation "gloves: each attack has prices of its own" and seven evenings |
| Magic Attack taken out | 1: that situation |
| Accuracy added | 1: that situation |

The tests beside the list notice all three.
