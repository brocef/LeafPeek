# Implement round 2

This round answers the code review of round 1 (comment 20261218T152704Z), on branch `gain-browser`.
- Main 2d256648, which holds the automatic letters item, was brought in first. The one conflict was the link list in
  `docs/compatibility.md`, where both sides' links were kept.
- The owner was playing, so only the affected test files were run, one at a time. The full suite was not run.

## A and B: the count

- **The rule.** Fitting alone cannot choose a count: a drawn 3 fits an 8, and a 0 fits a 3. `_count` now draws " x1" to
  " x999" (`MOST_ITEMS` = 999), each ending at the ending's pen. It counts the pixels where each drawing differs from the
  line: its ink that is not bright, plus letter-like pixels that are not its ink, counted from its pen (its space
  included). The count read is the one with the fewest such pixels, at least `LEAD` = 3 fewer than any other, and it must
  also fit (`_fits`).
  - The drawings are stacked once per font set (`_counts`), so all 999 are compared at once.
  - Making them takes 20 ms, the first time an item line's ending fits.
- **Made lines, "Orange Potion xN earned. (Use)" at 0.95:**
  - dark ground: every count from 1 to 999 is read right (999 of 999);
  - grey, noisy and sky: every seventh count, plus 100, 103, 108, 130, 150, 199 and 500, all 150 read right;
  - noisy ground at 0.6, 0.7 and 0.8, every third count: none wrong; 81, 81 and 50 of the 333 unread;
  - x1000 and x1234 are unread.
- **New tests:**
  - every count from 1 to 999 on dark ground (4 s, six lines to a picture);
  - the spread above on grey, noisy and sky: none wrong, and 90 % read;
  - counts over 999;
  - a count between two counts.
- The old x101 test is replaced.

## C: the hidden-beginning check

- **The cause.** `_clearly_absent` sliced the line from `pen - PAD`, which is negative for a long name. The fault was in
  where the slice began, not only in the check before it.
- **The fix.** The check now starts at the longer name's first ink column, `start`. A beginning left of the line counts
  as not clearly absent, so the line is unread.
- **New tests:**
  - "Star Word Bubble Ring x1 earned. (Equip)" raises nothing;
  - every name of the table the letters can draw, whole at x1, six to a picture, in parts of 600 names so that they can run
    side by side, raises no error and is never read as another name.
- **The whole table:**

  | Category | Read as itself | Unread | Wrong |
  |---|---|---|---|
  | Equip | 3894 | 57 | 0 |
  | Use | 371 | 76 | 0 |
  | Setup | 216 | 28 | 0 |
  | Etc | 395 | 11 | 0 |
  | Cash | 140 | 6 | 0 |

  - The unread ones are names wider than the area, and names that end a longer one, such as "Arrows for Bows".
  - 67 names have a letter the letters cannot draw and were left out.
- **The test's floor.** The test asks for 75 % read in each part. Use reads 83 %.

## Faster names

The whole table took 4 minutes at first. On plain ground nearly every Equip name passed the old filter, which only asked
for 8 free columns, so an Equip line tried about 5,400 names: 55 ms.

A name is now tried only where letters begin: letter-like pixels within `BEGINS` = 3 columns of its first column. An
Equip line now takes 8 ms, and the whole table 43 s.

The same names are read: two more Use and one more Etc than before.

## D: a test that fails for each rule

Each rule was taken out in turn, and the tests in `tests/test_gain_messages.py` run:

| Rule taken out | Test that fails |
|---|---|
| Blue telling yellow from white | `test_a_yellow_amount_over_pale_sky_is_read`, all 9 (unread without it) |
| The count's lead (`LEAD` = 0) | `test_a_count_between_two_counts_is_not_read[3]`: an 8 with 3 of its 5 own pixels dark is read as 3 |
| The 85 % shadow rule | `test_letters_on_pale_sky_do_not_fit_a_name_with_more_ink_where_they_cast_no_shadow`: "PPPPPP" on sky read as "BBBBBB" |
| `EXTRA` | `test_a_name_with_less_ink_does_not_fit_letters_with_more`, dark and grey: "BBBBBB" read as "PPPPPP" |
| The old slice in `_clearly_absent` | `test_star_word_bubble_ring_raises_no_error` |

P's ink lies wholly inside B's at the same width. That makes the shadow test and the `EXTRA` test mirror each other.

## E: documents

- `helpers/gain-messages`: the count rule, made lines' results, and that the Windows letters are needed. `font_set: auto`
  gives them.
- `docs/design.md` 8.4: the count rule, where a name may begin, and the Windows letters.
- `docs/compatibility.md`:
  - "Chrome | Windows" is now Supported. The evidence is the owner's 240 pictures, read through the readers listed in
    "Read from Chrome on Windows", and the automatic letters item.
  - The gain-message row's note now names the count rule.
- `tools/browser-share`: tried with Chrome on Windows for the gain messages.

## Measured again on the 240 pictures

- Lines read: 283 EXP, 282 party EXP, 77 mesos and 45 items. These are the same 45 items, all x1, none wrong.
- What the helper tells: EXP 5550 of the 9726 rise, 76 meso messages (3966), and 41 items.
- Time to read the area: first picture 4 ms; median 2.6 ms, 95 % 5.7 ms, at most 7.1 ms.

## Tests run on Windows

- `tests/test_gain_messages.py`: 221 passed.
- With `tests/test_gains.py`, `test_browser_gains.py` (the 240 pictures, not skipped), `test_browser_like.py`,
  `test_browser_recordings.py`, `test_items.py`, `test_rules.py` and `test_browser_share.py`: 314 passed, 12 skipped.
- `leafpeek check-rules leafpeek/`: clean.
- `tcw validate`: clean.

The full suite waits until the owner stops playing.
