# Spec: gain messages read from a browser's pictures

Revised after plan review round 1 (comment 20261218T143649Z): D2 is dropped, D3 reads items by drawing known names, a
helper change is added (D6), and the criteria and documents are corrected.

## Capability changes

- **Changed:** `leafpeek.capabilities/helpers/gain-messages`.
  - EXP, party EXP and meso messages are read from a browser's pictures of a doubled interface (Chrome on Windows).
  - Item messages there are read when exactly one known name, and one count, fits the line.
  - Its gaps name what is still not read there.
- **Changed:** `leafpeek.capabilities/plugins/progression-tracker`.
  - Its EXP comes from the status bar (`exp_progress`, `plugins/progression_tracker/main.py:92`), not from these
    messages, so it does not change.
  - Its mesos (`:104`) and items (`:107`) follow from the above.
  - Its gaps say that from a browser some meso and item lines come and go between two pictures. How many is not known: the
    status bar gives a truth for EXP only (section 3).

No taxonomy term changes. `docs/compatibility.md` gets a Windows statement of its own for these messages (D7).

## Problem

The owner played on Windows and shared the game from Chrome, and the Progression Tracker "struggled to watch meso gains and
doesn't have any items but it should" (the request). `leafpeek/builtin/gain_messages.py` reads lines by exact colour:
`_in_range` (`:148-151`) takes a pixel as ink only within `SLACK` (8) of the line's colour in each of blue, green and red.
`_item` (`:178-197`) then asks that every ink pixel be explained by letters. No rule there knows `from_browser()`.

## What was measured

**Pictures.** 240 pictures in a row from the share on this PC, 2026-12-18, while the owner played. They came from Chrome
159 on Windows, at 2560 × 1440 with the interface doubled, 1.12 s apart (5–95 %: 1.10–1.15 s). They are kept in
`~/LeafPeekData/debug/2026-12-18-browser-gain-frames/` with the gain area's crops (2× and halved) in `gain-crops/`. Each
picture was read the way the engine reads a browser's picture: halved from the block start `_doubled` picks, with the
windows letters. The scripts become `tools/measure_browser_gains.py` (plan step 1).

**Lines.** 968 line places ended in a bracket brighter than its shadow. The reader today reads **66** of them (7 %), all
with the windows letters; with the crossover letters it reads none. By step: 106 fail because the bracket itself is outside
the colour range, 176 are fainter than `FAINTEST`, and 620 fail at the letters (phrase or item).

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
the reader reads **642 of the 968** lines (283 EXP, 282 party EXP, 77 meso).

No read was found wrong:
- Each EXP line and the party line under it agree: (18, 4), (12, 2), (33, 7), (6, 1), (45, 5), (30, 3), (10, 1).
- Meso amounts checked by eye on the crops, including a "+8" that looks like a misread and is not, agree.
- The orchestrator's check of the same rule on the Mac's 60 crops read the 7 meso amounts seen by eye, and the EXP pairs
  agreed.

Changing `SLACK` alone reads fewer: 76 at 16, 112 at 32.

### 2. Item lines: pale sky behind the names

Item lines are white. Left of the lines the ground is pale sky. It passes any white rule loose enough for Chrome's ink, so
taking the text apart letter by letter (`_first_column`, `Font.texts`) finds no reading.
- A shadow test that drops "ink" patches without a dark down-right neighbour read 10 item lines, and all 10 were wrong
  fragments ("n", "w...", ".").
- It also lowered the EXP the helper told from 5485 to 5282. It is dropped.

**Drawing what could be there reads them** (the orchestrator's way, measured on the 240 pictures). A pixel is
*letter-like* when it is bright and has its shadow. Bright means at least the line's brightness less 20, where the line's
brightness is the 10th percentile on its last bracket. Having its shadow means it is brighter than its down-right
neighbour by 0.3 of the line's brightness. A drawing *fits* the columns it covers when:
- 90 % of its ink is bright;
- 85 % of its ink pixels whose down-right neighbour is not ink are letter-like;
- at most 10 letter-like pixels in those columns are not its ink.

Pale sky has no shadow, so it fails. In order:
1. " earned. (Category)" at the line's end, for each category;
2. " xN" before it, N from 1 to 100, and exactly one N fits;
3. each name of that category, whole or shortened, ending where " xN" starts, and exactly one fits with nothing letter-like
   in the 8 columns left of it.

Shortened names are tried as a beginning plus "...", 70 to 105 columns wide. The two seen, "Green Mushroo..." and "Delicious
Snow...", are 85 and 86 columns before the "...".

Result over the 240 pictures:

| | Lines |
|---|---|
| Endings that fit | 46 |
| With exactly one count | 45 |
| Read: one count and exactly one name | **39**: Lupin's Banana, Green Mushroo..., Delicious Snow..., Red Potion, Orange Potion, Lupin Doll; all x1 |
| With two or more names that fit | 0 |
| Read wrongly, checked by eye | **0** |

**Counted by eye:** 44 item lines at line brightness 160 or more (strength 0.63 or more). 34 of them are read. The 10 not
read are 000976/2, 001011/3, 001013/2, 001017/0, 001038/1, 001038/3, 001039/0, 001069/1, 001151/1 and 001191/1 (picture/place).
In at least three (000976/2, 001038/3, 001039/0) a monster or the map's artwork crosses the count or the ending. The rest
are read in implement round 1 to say which test each fails.

5 fainter lines (strength 0.46–0.61) are also read, all right. With the allowance of stray letter-like pixels at 2 rather
than 10, it reads 13; at 5, 26; none wrongly either way.

**Time.** With names drawn only where an ending fits, a line takes 0.2 ms at the median, 0.6 ms at 95 % and 91 ms at most,
on this PC. The slowest is a line where an Etc ending fits and all 406 Etc names, with their short forms, are drawn. Drawing
each category's names once and keeping them per font set cuts that.

### 3. Lines that come and go, and what the helper tells

Lines fade fast against one picture a second:
- The newest line is first seen at strength 0.56–0.96 (5–95 %, median 0.84), from 217 newest-place lines.
- Lines seen at 0.84–0.94 are often below 0.45, or gone, in the next picture.

So most lines are in one or two pictures. Kills repeat the same messages, so the same text in two pictures can be one line
or two. The share's rate is its own item (filed 2026-12-18): encoding one PNG takes 1.1 s.

The status bar's EXP, read in all 240 pictures with no level gained, rose by **9726**. The `gains` helper, run over the
pictures in order at their own times:

| Lines read with | EXP told | Of the bar's rise | Meso lines told | Items told |
|---|---|---|---|---|
| Today's reader | 896 | 9 % | 18 | 0 (1 `item_not_in_table`) |
| Brightness rule | 5485 | 56 % | 77 | 0 |
| Brightness rule and item drawing | 5569 | 57 % | 77 | **9** of 39 item lines read |

- The EXP told stays under the bar's rise, so there is no double counting in total. The helper's EXP is not what the
  Progression Tracker shows (`exp_progress`), but it is the only truth available, so it is the check on the helper.
- The 77 meso lines read are 77 told. No meso truth was measured, because the inventory was closed.
- **The helper drops most items.** `Gains._tell` (`helpers/gains.py:60-62`) believes an item read below `SURE` (0.95)
  only when the same name is read again in that place. Over bright ground on the game's own capture a faded name can turn
  one letter into another, and the next picture comes a fraction of a second later. In a browser's pictures most lines are
  read once, and a name found by drawing cannot change a letter: it is a whole known name or nothing.

`gain_unread` stayed empty in every run, because `_unread` (`:200-207`) uses the same colour range.

## Decisions

**D1. A browser ink rule, only when `from_browser()`.** (Accepted at review.)
- In a browser's picture, `_in_range` takes ink by brightness (within `BROWSER_SLACK` = 12 of the colour's brightness at
  that strength) and tells yellow from white by blue (`BLUE_GAP` = 60), as section 1 measured.
- The strength is still taken from min(green, red) as today. `_phrase` and `_unread` use the rule.
- LeafPeek's own capture keeps today's `_in_range` exactly.

**D2. Dropped.** No rule removes ground from EXP and meso lines. D3 does not need one: its shadow test is in the fit.

**D3. Item lines in a browser's picture are read by drawing known names** (section 2), in `_item_drawn`, called instead of
`_item` when `from_browser()`.
- **Fit.** As measured: ending, then exactly one count of 1 to 100, then exactly one name (`EXTRA` = 10 stray pixels).
- **A name that ends another name** ("Banana" and "Lupin's Banana"). The shorter one has the longer one's letters in the 8
  columns left of it, so it fails. If two still fit, the line is unread.
- **More than 100.** Not tried, so unread.
- **I and l.** The letters have no capital I (`font()` drops it, as it looks like l). A name is drawn with each I drawn
  as l. A shown form is told as the table's name; two names that draw alike both fit, so the line is unread.
- **Shortened forms that several names share.** One shown form, so it fits once; `identify` and `items.known` keep today's
  rules. It is told without a single ID, as today.
- **A name not in the table.** It cannot be drawn, so the line is unread. It is not told as `item_not_in_table`, which
  remains for the game's own capture.
- **Letters the windows set lacks.** A name or ending with one is not tried. If the ending cannot be drawn, no item line is
  read with that set.
- **Time.** Names are drawn only where an ending and one count fit. Each category's drawings are made once per font set
  and kept.

**D4. Unread is told.** (Accepted.) `_unread` uses D1's rule, so a fresh, bright line ending in a bracket that is not read
is told as `gain_unread` in a browser's picture too.

**D5. The helper's count of new lines is not changed in this item.** Telling a repeated line from a new one waits for the
share's picture rate item, as more pictures change the question.

**D6. An item found by drawing is believed at once.** `GainLine` gets `drawn: bool = False`, which `_item_drawn` sets.
`Gains._tell` skips the "read twice below SURE" wait for a drawn line. Every other line, and every line from the game's
own capture, is treated as today.

**D7. Compatibility.** `docs/compatibility.md`'s browser readers table is "Read from Chrome on a Mac". A table "Read from
Chrome on Windows" is added beside it, with this row marked Supported at 2× and Untested at 1×, a note on items, and the
evidence. Rows not measured on Windows are marked Untested there.

## Acceptance criteria

1. Over the 240 measured pictures (owner's data, skipped without it):
   - the reader reads at least 600 of the 968 bracketed lines as EXP, party EXP or meso;
   - every EXP read agrees with the party EXP under it where both are read;
   - at least 34 of the 44 item lines counted by eye at line brightness 160 or more are read;
   - no item line is read wrongly: every item read is in the list checked by eye in implement round 1.
2. Over the same pictures, the `gains` helper tells:
   - at least 50 % of the status bar's EXP rise, and never more than 100 %;
   - at least 30 items.
3. Made pictures (`tests/browser_like.py`, `smooth=True`, doubled and halved as the engine does) of each phrase at strengths
   1.0, 0.8 and 0.6, on dark, grey and noisy ground, are read right with the windows letters. A faded number is never read
   wrongly (today's test, in browser pictures).
4. Made item lines in browser pictures:
   - a known name, whole and shortened, over dark ground and over pale sky, is read with its count;
   - a name that ends another name is read as the one drawn;
   - a line whose count is hidden is unread;
   - a name the table lacks is unread and not told;
   - a count over 100 is unread.
5. A fresh line of another kind in a browser picture is told as unread.
6. What LeafPeek's own capture reads does not change: every test in `tests/test_gain_messages.py` and `tests/test_gains.py`
   passes unchanged, as do the recording tests. D6 changes nothing for a line that is not drawn.
7. Reading the gain area of one browser picture takes less than 50 ms at the 95th percentile over the 240 pictures on this
   PC.
8. `docs/compatibility.md` has its Windows table (D7). The two capabilities' gaps say what criteria 1 and 2 measured, and
   that how many meso and item lines come and go unseen is not known.

## Constraints

- A wrong amount or item is worse than an unread line (request).
- No whole frame and no crop showing a player's name is committed. The measured pictures stay in the data folder. Tests
  over them are skipped without it, as `tests/test_browser_recordings.py` does.
- No full test run while the owner plays (orchestrator, 2026-12-18).
