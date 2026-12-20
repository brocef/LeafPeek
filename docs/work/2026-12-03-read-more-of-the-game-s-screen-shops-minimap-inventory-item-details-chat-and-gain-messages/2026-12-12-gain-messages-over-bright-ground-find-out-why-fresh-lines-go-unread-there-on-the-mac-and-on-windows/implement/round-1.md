# Implement round 1

Branch `item-second-try`. Nothing changed in `leafpeek/platform/`, the dependencies, `Gains`, the digits or `_phrase`.

## What was done

- **The second try:** `_item_by_shadow`, `_cast` and `_says` in `leafpeek/builtin/gain_messages.py`, asked by `_item` where it found no text.
- **The names:** `_names` lists the texts and where each begins, and draws nothing. `_drawing` keeps what it drew.

## Decisions

- **A name that ends a longer known one is always refused,** not only when the ground there shows letters. The looser check would add 22 wrong names
  behind solid windows. The price is 127 of 8,333 further right lines (37 of 2,925 over pale ground) and the two Leaf messages.
- **`_doubtful` alone is not enough.** With it only, the second try added 8 wrong names behind a see-through window and 23 behind a solid one. The exact
  check (`_says`) came from this.
- **Main's own 21 wrong names are not touched.** The spec proposes a check for them that costs 7 of 11,160 lines.

## Before and after

Main's reader and the new one, on this computer's recordings (1,597 pictures with the message area) and the 240 kept browser pictures:

| | Read by both, the same | Changed | Added |
|---|---|---|---|
| own capture | 655 lines | 0 | 29 |
| browser | 687 lines | 0 | 0 |

`Gains` on the Windows recording tells 20 items instead of 16, all real. The lines now read also keep its place in the stack: it tells
15 meso messages instead of 17, which is the true number, and 729 EXP instead of 751.

### The Mac's recordings

Read by the orchestrator on the Mac: all 7,028 pictures of 86 recordings, each with that day's main and with this branch's `gain_messages.py` (bcca8c4d)
inside it, with both sets of letters.

- **Lines:** main reads 5,203; the branch reads the same 5,203 and 74 more, in 68 pictures. None changed, none lost. With the Windows letters both read none, as
  expected of Mac recordings.
- **The 74 new lines** were compared with their pictures by eye, by the orchestrator: all right. They are of 11 items, with a strength from 0.43 to 1.0.
- **`gain_unread`** differs in 9 pictures, where a line is now read.
- **Messages told by `Gains`:** 1,074 EXP and 164 meso messages, the same in both. Items 152 before and 153 after: the new one is a Wild Boar Tooth in
  `party-exp-missed`, seen in two pictures, and right. Three others are told earlier (by 0.35, 1.03 and 0.75 seconds). None is told twice.
- **Control:** of the five pale fixture lines main reads none and the branch four. Leaf stays unread, on purpose.

43,432 made lines (Windows letters):

| | Right, main | Right, branch | Wrong, main | Wrong, branch |
|---|---|---|---|---|
| whole | 11,160 | 19,204 | 0 | 0 |
| whole, over pale ground | 693 | 3,565 | 0 | 0 |
| see-through window over the beginning | 311 | 503 | 21 | 21 |
| solid window over the beginning | 311 | 503 | 23 | 23 |
| one letter changed, read as a known name | | | 6 | 8 |

The two more in the last row differ from the known name only by an l for a capital I, which the game draws alike.

## Tests

- `tests/test_gain_second_try.py`, with both sets of letters: 54 of its 95 cases fail without the second try. The others check what must not be read.
- Broken once each, 12 parts: every one fails at least two cases.

- After merging origin/main (8f50145e): the recordings compared again against main's reader of then, every figure the same; gain-related test files 1667 passed, 176 skipped; check-rules exit 0; validate only the known errors.

- After merging main cdeab65c (0be3fd44): the reader is the one the Mac measured; related test files 1928 passed, 241 skipped; check-rules exit 0; validate only the known errors.
- The full suite on the Mac at 0be3fd44, run by the orchestrator: 7,283 passed, 155 skipped, none failed, exit code 0, in 22 minutes.
- Main eaf957b7 merged in afterwards; the reader is unchanged.
- After merging main e568e22c (8f273582), with the wider Windows "j": the reader is unchanged; the recordings compared again against that main's reader, every figure the same; related test files 4539 passed, 306 skipped; check-rules exit 0; validate only the known errors.
- After merging main 69ceae2f (ed520df2): the reader is unchanged. The full suite on Windows, at the lowest priority, with no MapleStory running: 7,412 passed, 449 skipped, none failed, in 41 minutes.

## Time

On Windows, with MapleStory closed, after merging main 69ceae2f. Main's reader and the new one in turns, in one process. Another game (TFT) was running, using about one of the 16 cores, and the
browser share was not stopped. Neither mattered: no pictures were arriving at the share, which used no measurable processor time, and old and new were taken in turns, so both met the same conditions.
The single pictures were measured in two runs, which agree within 4 points.

The whole analysis, over 120 pictures spread evenly over the Windows recording `win-fonts-gain-messages-1`, the median of 8 each:

| Pictures | Number | Main | Branch | Branch / main |
|---|---|---|---|---|
| **All** | 120 | 22.61 ms | 23.50 ms | **1.040** |
| no line read | 75 | 22.27 ms | 23.01 ms | 1.033 |
| 1 or 2 lines read | 32 | 21.80 ms | 22.63 ms | 1.038 |
| 3 or more lines read | 13 | 26.51 ms | 28.50 ms | 1.075 |

**Criterion 6 is met:** the limit is 5 % on ordinary pictures, which means the mean over this even mix (see "Autonomous decisions"). It does not hold for every picture: 33 of the 120 are above 5 % by
themselves, the largest ratio is 1.27, and at most 6.6 ms are added to one picture.

Single pictures, the whole analysis and the message reader alone:

| Picture | Analysis, main | Branch | Ratio | Reader, main | Branch |
|---|---|---|---|---|---|
| no message | 27.4 ms | 27.7 ms | 1.01 (1.04 in the other run) | 1.3 ms | 1.9 ms |
| dark ground, messages | 22.7 ms | 25.1 ms | 1.11 | 7.5 ms | 9.9 ms |
| pale ground, several messages | 41.6 ms | 47.2 ms | 1.14 (1.13) | 28.6 ms | 34.2 ms |
| pale ground, faded messages | 24.7 ms | 27.1 ms | 1.10 (1.07) | 11.3 ms | 13.1 ms |

**The worst picture,** made for this: six Equip lines over pale ground with names the tables lack, which nothing reads. The message reader takes 203 ms instead of 23 ms, at most 237 ms. Six such
lines that are read take 83 ms instead of 24 ms. No recorded picture came near this.

**The first line of a category** is quicker: the list of Equip's names takes about 0.04 s to make instead of 1.4 s, because nothing is drawn for it. Main's list was made first each time, so a part of
its time may be the loading of the tables.

## Autonomous decisions

- **The mean counts for the time limit.** "An ordinary picture" in criterion 6 means the mean over the even mix of the recording. Decided by the orchestrator on 2026-12-19.
- **The worst made picture is accepted:** six pale Equip messages at once, all with names the tables lack; nothing is read wrongly there. Decided by the orchestrator on 2026-12-19.
