# Cases: the gain messages

`leafpeek/builtin/gain_messages.py`, and what follows its lines over time, `leafpeek/helpers/gains.py`. The shop's part has the letters, `item_name`, `with_capital_i` and `_known_readings` already.

In the module: 33 named numbers, 28 numbers in comparisons, 66 comparisons. The numbers in slices, arguments and sums are counted by the tool that plants faults in Rust.

## Single cases

| Function | What is given | The cases |
|---|---|---|
| `_phrase` | one line, 11 x 300, exact or a browser's | each phrase with 1 to 7 digits; yellow and white; the strength just over and under `FAINTEST`; the phrase's ink with just 8 % missing; a digit with cost 6 and 7; two digits 2 and 3 apart; `BRIGHTER` just reached |
| `_could_be_another` | the same | a 3 that is an 8 without its left side, at the limit of `FOR_ANOTHER`; `DARKER` and `SHADOW` a level either way |
| `_item`, `_item_by_shadow` | the same | each of the four tries for a bracket on something bright (0, 0.03, 0.06, 0.11); no text, one, two; a line cut off at 7 and 8 empty columns |
| `_item_drawn` | a browser's line | each category; counts 1, 9, 10, 99, 100, 999, and 1000, which is not read; a count `LEAD` apart and one less; 90 % of the ink, 85 % of the shadow, and `EXTRA` letter-like pixels, each just reached and just not |
| `_put_right`, `_made_from`, `_doubtful`, `_there` | line, text, strength | an i made an l; 3 and 4 pixels added; a shortened name 69, 70, 105 and 106 columns wide; a longer name half hidden |
| `alike` | two lines, no picture | equal; one shortened; two known names a letter apart; a misread one |
| `_the_one`, `_names`, `_longer` | names, no picture | "Blue Seraph..." and "Blue Seraphis"; "Bloody Mant..."; names that end another |
| `_first_column`, `_unread`, `_cast`, `_says` | ink or a line | the limits of each |
| `_right_edge`, `_ends_before_bars` | a size, and a picture with black bars | 4:3, 16:10 and 16:9 in a wider screen; a bar 12 and 13 bright; 7 and 8 columns narrower |

One line is 10 kB as plain bytes. So about 400 cases need the packed form first.

## Made pictures

- **`locate`:** the bar with black bars left and right, at normal and double size, exact and sent in parts (`_in_a_part` gives more than one place).
- **The whole reader:** six lines, newest first, with gaps between them; over the four grounds of the tests (dark, grey, bright, noisy) and pale sky; both letter sets; a browser's pictures of all four starts. `tests/test_gain_messages.py` draws all of these (`write`, `background`, `sky_behind`, `item_lines`).
- **At limits:** strength in steps of 0.01 around 0.45 and 0.85; ink `SLACK` and `BROWSER_SLACK` off; `BLUE_GAP`; `NO_SHADOW`.
- **Every name once.** The tests read each name of the tables back. In a book that is 16,000 lines, so it holds the names by their hash: one answer for a hundred names, with the names drawn by Rust itself. Drawing is asked by cases of its own.

## Only a sequence shows it

All of `helpers/gains.py`: 17 named numbers (`FASTEST` to `STILL`) and `_moved`, `_can_lose`, `_kept`. It needs no pictures. A line of its book holds a list of readings with their times, and after each the events told. To hold:

- lines that fade at 0.1, 0.2 and 1.2 a second, with pictures 0.1, 0.25 and 1 second apart;
- the same message again, once and three times, with and without fading;
- a picture sent again; a line hidden for one picture; a stack that moves by 1 to 6;
- a name the table lacks, read once, twice, and otherwise the second time;
- `stint_started`, and a time without readings.

`tests/test_gains.py` and `test_gains_names.py` have these as lists of lines already.

## What the method does not show

- **The scores in `_moved` are sums of fractions.** Two equal scores are decided by the order in which they are added. Rust must add in Python's order, and cases with equal scores must be looked for, not hoped for.
- **`_brighter() @ light` is a matrix product,** whose last digits depend on the library and the processor. It only sorts out, with a margin of 1; `_phrase` then decides exactly. So Rust needs no equal product, but a case that lies between `BRIGHTER - 1` and `BRIGHTER`.
- **`np.percentile` and `np.median`** are in the book of functions. `statistics.median` is another one (of two, the mean).
- **Where Python walks a set:** `_put_right` joins sets and takes the only member, which is safe. `_longer` sorts. `_names` keeps the order of the table.
- **Speed.** `_names("Equip")` makes 16,000 shown forms at the first line. The book does not see how long that takes.
