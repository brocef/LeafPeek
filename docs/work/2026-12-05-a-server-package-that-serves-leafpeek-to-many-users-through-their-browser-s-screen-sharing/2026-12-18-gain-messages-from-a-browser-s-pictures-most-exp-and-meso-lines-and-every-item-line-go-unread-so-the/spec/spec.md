# Spec: gain messages read from a browser's pictures

## Capability changes

- **Changed:** `leafpeek.capabilities/helpers/gain-messages`. EXP, party EXP and meso messages are read from a browser's
  pictures of a doubled interface (Chrome on Windows), and item messages there only when the whole name is in the item
  table. Its gaps name what is still not read there.
- **Changed:** `leafpeek.capabilities/plugins/progression-tracker`. Its counts from a browser's pictures follow from the
  above. Its gaps say how much of the EXP it counted in the measured run.

No taxonomy term changes. `docs/compatibility.md` row "EXP, meso and item messages" changes from Untested to what the
criteria below show.

## Problem

The owner played on Windows and shared the game from Chrome, and the Progression Tracker "struggled to watch meso gains and
doesn't have any items but it should" (the request). `leafpeek/builtin/gain_messages.py` reads lines by exact colour:
`_in_range` (`:148-151`) takes a pixel as ink only within `SLACK` (8) of the line's colour in each of blue, green and red.
`_item` (`:178-197`) then asks that every ink pixel be explained by letters. No rule there knows `from_browser()`.

## What was measured

**Pictures.** 240 pictures in a row from the share on this PC, 2026-12-18, while the owner played. They came from Chrome
159 on Windows, at 2560 × 1440 with the interface doubled, 1.12 s apart (5–95 %: 1.10–1.15 s). They are kept in
`~/LeafPeekData/debug/2026-12-18-browser-gain-frames/` with the gain area's crops (2× and halved) in `gain-crops/`. The
numbers below come from the scripts the plan keeps as `tools/measure_browser_gains.py` (plan step 1). Each picture was read
the way the engine reads a browser's picture: halved from the block start `_doubled` picks, with the windows letters.

**Lines.** 968 line places ended in a bracket brighter than its shadow (`line-stats.json`). The reader today reads **66**
of them (7 %), all with the windows letters; with the crossover letters it reads none. By step: 106 fail because the
bracket itself is outside the colour range, 176 are fainter than `FAINTEST`, and 620 fail at the letters (phrase or item).

### 1. Colour: the main cause, for EXP and meso lines

Chrome's pictures keep brightness for every pixel but colour only per 2 × 2 block, spread into the pixels around it
(`tests/browser_like.py`, `smooth`). On the halved picture the measured ink is:

| Ink | Game's colour (B, G, R) | Measured in Chrome's pictures (B, G, R) |
|---|---|---|
| Yellow, strength 0.88 | about (28, 224, 224) | B 65–111 (5–95 %), G 227–253, R 195–243; G and R up to 49 apart |
| White, strength 0.95 | about (242, 242, 242) | B 230–243, G 244–254, R 238–254 |

With a range of ±8 per channel, almost no yellow ink passes: on a clear "Bonus EXP for PARTY (+1)" at strength 0.88, 92 %
of the phrase's ink is outside it.

A rule by **brightness** (BT.709, `status_bar.brightness`'s weights) passes most of it. Ink is a pixel whose brightness is
within 12 of the colour's brightness at the line's strength (up to what the ground can add as it fades). Its colour is
told only by blue: yellow has blue at least 60 below its brightness, white has blue less than 60 below it. With that rule
alone the reader reads **642 of the 968** lines (283 EXP, 282 party EXP, 77 meso, no item).

No read was found wrong:
- Each EXP line and the party line under it agree: (18, 4), (12, 2), (33, 7), (6, 1), (45, 5), (30, 3), (10, 1).
- Meso amounts checked by eye on the crops, including a "+8" that looks like a misread and is not, agree.

Changing `SLACK` alone reads fewer: 76 at 16, 112 at 32.

### 2. Bright ground: why no item line is read

Item lines are white. Left of the lines the ground is pale sky (brightness above 200, blue near it). It passes any white
rule loose enough for Chrome's ink, so the text never starts after 8 empty columns (`_first_column`), and
`Font.texts` finds no reading that explains the ground.

A test that drops every patch of "ink" with a pixel whose down-right neighbour is neither ink nor dark removes the ground:
real letters always have their black shadow there. It reads 10 item lines, and **all 10 are wrong**: fragments such as "n",
"w...", "." and "roo...", made where the cut ground left 8 empty columns inside the name. Three of them reach the helper as
`item_not_in_table`.

Of the lines still unread under the brightness rule, 116 are strong (strength 0.6 or more): 72 white and 44 yellow. By the
30th percentile of brightness across the line from column 150, only 4 of those lie on bright ground there. The bright
ground that matters for items is left of that, behind the start of the name.

### 3. Lines that come and go between pictures

Lines fade fast against one picture a second:
- The newest line is first seen at strength 0.56–0.96 (5–95 %, median 0.84), from 217 newest-place lines.
- Lines seen at 0.84–0.94 are often below 0.45, or gone, in the next picture.

So most lines are in one or two pictures. Kills repeat the same messages ("You received EXP (+18)" then "Bonus EXP for
PARTY (+4)", again and again), so the same text in two pictures can be one line or two.

**What the counts come to.** The status bar's EXP, read in all 240 pictures with no level gained, rose by **9726**. Running
the `gains` helper over the pictures in order, at their own times:

| Lines read with | EXP told | Of the bar's rise | Meso lines told | Items |
|---|---|---|---|---|
| Today's reader | 896 | 9 % | 18 | 0, and 1 `item_not_in_table` |
| Brightness rule | 5485 | 56 % | 77 | 0 |
| Brightness rule and shadow test | 5282 | 54 % | 77 | 0, and 3 `item_not_in_table` |

The EXP told stays under the bar's rise, so these runs show no double counting in total. They cannot show that no single
line was counted twice and another missed. The 77 meso lines read are 77 told: no meso line was read in two pictures as one
line. No meso truth was measured, because the inventory was closed.

`gain_unread` stayed empty in every run, because `_unread` (`:200-207`) uses the same colour range.

## Decisions

**D1. A browser ink rule, only when `from_browser()`.**
- In a browser's picture, `_in_range` takes ink by brightness (within `BROWSER_SLACK` = 12 of the colour's brightness at
  that strength) and tells yellow from white by blue (`BLUE_GAP` = 60), as measured in section 1.
- The strength is still taken from min(green, red) as today. `_phrase`, `_item` and `_unread` all use the rule.
- LeafPeek's own capture keeps today's `_in_range` exactly: the tests that read the Mac's and Windows' recordings do not
  change.

**D2. Ground is not ink.** In a browser's picture, a connected patch of ink is dropped when one of its pixels has a
down-right neighbour that is neither ink nor dark. The game draws every letter with a black shadow one pixel down and
right, and ground has none (section 2).

**D3. An item line from a browser is read only when nothing about it is a guess.** On top of today's rules, an item line
in a browser's picture is read only when all of these hold:
- the text found starts with a capital letter;
- no patch was dropped by D2 inside the text's span, nor within 8 columns left of it;
- the name, whole or shortened with "...", is in the item table (`items.known`) for its category.

Otherwise it is unread. Measured today, this reads no item line in the 240 pictures and none wrongly. Implement round 1
reports how many it reads, and the criterion is that none is wrong. If it reads none, the gap says so, and a further item
(separating white letters from pale sky) follows.

**D4. Unread is told.** `_unread` uses D1's rule, so a fresh, bright line ending in a bracket that is not read is told as
`gain_unread` in a browser's picture too.

**D5. Counting is not changed in this item.** The `gains` helper is left as it is. Section 3 shows its totals stay under
the truth with the new reads. Telling a repeated line from a new one at one picture a second needs a measured truth per
line, which this run does not have. It is filed as a follow-up item, named in the capability's gaps.

## Acceptance criteria

1. Over the 240 measured pictures (owner's data, skipped without it), the reader with D1–D3 reads at least 600 of the 968
   bracketed lines as EXP, party EXP or meso. Every EXP read agrees with the party EXP under it where both are read. No
   item line is read wrongly: each item read is checked by eye in implement and listed there.
2. Over the same pictures, the `gains` helper tells at least 50 % of the status bar's EXP rise, and never more than 100 %.
3. Made pictures (`tests/browser_like.py`, `smooth=True`, doubled and halved as the engine does) of each phrase at strengths
   1.0, 0.8 and 0.6, on dark, grey and noisy ground, are read right with the windows letters. A faded number is never read
   wrongly (today's test, in browser pictures).
4. A made item line in a browser picture, over bright ground, whose start the ground hides, is not read. A whole one over
   dark ground, with a name the table has, is read. A fragment whose name the table lacks is not read and is not told as an
   item.
5. A fresh line of another kind in a browser picture is told as unread (today's test, in browser pictures).
6. What LeafPeek's own capture reads does not change: every test in `tests/test_gain_messages.py` and `tests/test_gains.py`
   passes unchanged, as do the recording tests.
7. `docs/compatibility.md`'s row and the two capabilities' gaps say what criteria 1 and 2 measured.

## Constraints

- A wrong amount or item is worse than an unread line (request).
- No whole frame and no crop showing a player's name is committed. The measured pictures stay in the data folder. Tests
  over them are skipped without it, as `tests/test_browser_recordings.py` does.
- No full test run while the owner plays (orchestrator, 2026-12-18).
