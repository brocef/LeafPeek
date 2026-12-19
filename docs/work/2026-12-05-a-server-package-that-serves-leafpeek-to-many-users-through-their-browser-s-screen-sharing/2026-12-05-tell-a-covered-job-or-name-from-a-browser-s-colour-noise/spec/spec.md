# Spec: tell a covered job or name from a browser's colour noise

Written 2026-12-19. It waits for an answer to the question under "Decision needed". No code is changed yet.

## Capability changes

- `leafpeek.capabilities/reading/status-bar` (changed): the job and name are read from a browser's pictures of a normal-size interface,
  wherever the browser's colour blocks start. The gap text that says they are reported covered there goes.
- No taxonomy change.

## Problem

### How often it happens

Pictures in `~/LeafPeekData/browser-check`, read with today's code:

| Pictures | Interface | Count | Job and name refused |
|---|---|---|---|
| Chrome on a Mac, share of 2026-12-05 21:05 | normal size | 7 | 7 |
| Chrome on a Mac, share of 2026-12-06 00:00 | normal size | 7 | 0 |
| Chrome on a Mac, eight other shares | double size | 34 | 0 |
| Chrome on a Mac, status bar not found | - | 2 | does not apply |
| LeafPeek's own capture (`native-compare`) | double size | 1 | 0 |

- Every refusal comes from one check: a pixel more than `STEADY` (4) from its row's middle (`leafpeek/builtin/status_bar.py:204`).
- The letters themselves are the same, pixel for pixel, in the refused share and in the one that was read.

### The cause is one column, not noise

In the refused share only column 0 of the two areas is over the limit. The pixel to its left is neutral dark grey, and the bar is bluish.
Chrome keeps one colour for each 2 x 2 block, so column 0 loses part of the bar's tint (up to 6 steps). Its brightness is right.

It depends only on where the blocks start. When the area begins on an odd column of the picture, every picture is refused. On an even column it
is read. The area began at column 363 in the refused share and at 364 in the other, both in a 1366 wide window.

By the status bar's place (`expected_place`), a share that starts at the window's left edge gives an odd column at 1366 wide and an even one at
1024, 1280 and 1920 wide. Why the second share was one column further right is not known.

### Browser copies of the recordings

`tests/browser_like.py` averages the two columns of a block. Chrome's real pictures fit another model: the colour of the block's **left** column, rows
averaged, then blended between blocks. With it both normal-size shares are matched to within 2 steps, about 90% of the pixels exactly.

812 recorded pictures with job and name in plain view (every 8th picture; 16 different status bars, 2 characters), sent through the fitted model:

| Size | Blocks start on | Name refused | Job refused |
|---|---|---|---|
| normal | even column | 0% | 0% |
| normal | odd column | 100% | 100% |
| double | even column | 0% | 0% |
| double | odd column | 0.4% | 99.6 to 100% |

With half a step of noise added, the job is also refused in 50% at normal size for one of the two even starts, and the name in 20% at double size for
the odd ones. No real picture at double size had its blocks on an odd column.

### What a player loses

The status bar's pixels did not change at all during the refused share, so waiting does not help: the name was refused in all 7 kept pictures, over 29
seconds, and the sibling item records 30 of 30. Where it happens, the name and job stay unread **for the whole share**.

- The stint has no character name, and no job is shown.
- A change to another character is noticed only by the level, the EXP or an absence (design section 7.4).
- Market Analyzer cannot tell the player's own shop by its seller (`leafpeek/plugins/market_analyzer/visits.py:63`).

So the item is worth doing: it is rare as a kind of share, but total where it occurs, and 1366 x 768 is a supported size.

## Goals

- In a browser's pictures, read a job or name in plain view wherever the colour blocks start.
- Let through fewer wrong names than today in a browser's pictures.
- LeafPeek's own capture reads exactly as today.

## Non-goals

- The inventory and shops at normal size; other browsers; Chrome on Windows (no picture of it is in the data folder here).
- Names covered by something of exactly the bar's own colour (see "What is left").
- Correcting `browser_like` for the other readers' tests. That needs an item of its own.

## Design

Only when `from_browser()` is true, in `_text_ink` and the three readers that use it:

1. **Column 0 is judged by brightness alone.** Its brightness must be within `STEADY` of its row's middle; its colour is not compared. Text starts at
   column 4, so no letter is there. All other columns keep today's check.
2. **The letters' edge must show (names only).** The game draws one fixed colour, (69, 62, 56), on every pixel directly above, below or beside a
   letter, and plain bar at the corners. Each pixel that is not letter must be within 2.0 in brightness of what is expected there: the edge beside a
   letter, the bar elsewhere. A picture that is darker as a whole is allowed for, as today.
3. **The bar's tint must show (names only).** Red less blue within 3 of the bar's own, from column 2 on, at least 2 columns and 1 row from a letter.

Step 2 works because a cover that hides part of a letter also hides that letter's edge, or leaves an edge with no letter. The edge is about 5 steps
brighter than the bar, so one plain colour cannot pass for both. Chrome keeps brightness for every pixel, so it does not matter where the blocks start.

The edge was the same in all 16 recorded status bars, and beside the job's letters in the two Windows test pictures (180 of 180 pixels each).

**The job needs only step 1.** No rectangle that hides or adds ink turns one of the 23 jobs into another.

### Why not the patch averages the request suggests

They address noise, and the cause is one column. Step 1 alone is also not enough: it lets through as many wrong names on an odd start as today's check
does on an even one.

## Measurements

### Names gained

- All 7 refused real pictures are read, job and name. No real picture that is read today is lost.
- Of 582 drawn names (3 to 12 letters), today's check reads none on an odd start at normal size. The new rule reads all 582 at each start with noise of 0
  or 0.5, which is what the real pictures show.

### Wrong names

Every rectangle that leaves the ink of another readable name was listed: 9,109 covers over 182 three-letter names, from 1 row or column up. They were
painted in random colours, mostly greys near the bar's brightness and colours near the bar, and sent through the fitted model at normal size.

| Blocks start on | Covers tried | Wrong names today | Step 1 and 2 | Steps 1 to 3 |
|---|---|---|---|---|
| even column | 309,706 | 9,932 | 1,392 | 466 |
| odd column | 309,706 | 33 | 1,642 | 529 |

- **Today's check already gives wrong names in a browser's pictures** when the blocks start on an even column: a thin grey cover loses half its colour
  difference. With the top 2 rows under a plain grey (56, 56, 56), "hana" is read as "nana" today, and "hero" as "nero".
- Criterion 5 was run on the model with steps 1 to 3: the three names are read in plain view in all 24 cases (four starts, two sizes), and none of the
  19,872 covered pictures is read at all. Today's check gives 6 wrong names there.
- At double size (227,725 covers, steps 1 and 2 only) wrong names fall from 8,595 to 1,284.
- **The pointer's hand,** a sample of its forms at every place over the name (226,800 placements at normal size, 45,360 at double): no wrong name, today or
  with steps 1 and 2. Step 3 can only refuse more.
- `character_name_folded` is the value measured throughout. `character_name` uses the same check and refuses more.

### What is left

Every wrong name left is of one kind: whole letters at the end of the name hidden by a cover whose colour is within 5 steps of the bar's own. "h" read as
"n", and every other change within a letter, is gone.

LeafPeek's own capture accepts 985 of the 995 that are left, because such a cover looks like an empty bar. No picture can tell them apart.

## Decision needed

The brief says that any wrong name that today's check would have refused rules a proposal out. **Read to the letter, this one is ruled out:** on an odd
start today's check refuses nearly everything, so nearly all of the 529 count. So would any rule that reads names there at all.

The choices:

- **A (recommended):** accept the rule, judged by "no wrong name beyond covers in the bar's own colour". Wrong names in a browser's pictures fall about tenfold
  in total, and the refused shares are read.
- **B:** use steps 2 and 3 without step 1. The wrong names that exist today mostly go, and the 1366 wide share stays unread.
- **C:** step 1 for the job only, which cannot be read wrong, and the name as today.
- **D:** close the item. The wrong names on even starts then need an item of their own.

## Acceptance criteria

For choice A:

1. The 7 pictures of share `20261205-210557` read the same job and name as share `20261206-000030`, which reads as before. Skipped without the data folder.
2. Every other picture in `browser-check` reads the same status bar values as before.
3. With `browser` false, every status bar value and reason is the same as before on every recorded picture.
4. A test helper with the fitted model is within 2 steps of both real normal-size shares in the job's and name's areas. Skipped without the data folder.
5. With that helper, at all four block starts and both sizes: "hana", "hero" and "Roxy" are read in plain view, and are never read as another name under a
   cover of 1 to 9 rows from the top or the bottom, in greys 48 to 67, (60, 50, 45), black and white.
6. The same names under the pointer's hand, at every place, are read right or not at all.
7. The gap text of the capability, `docs/design.md` ("Near copies from a browser", and 7.4's "What is not noticed") and `docs/compatibility.md` say what is
   read now.

## Risks

- **The margin in brightness is small.** The real pictures are off by 1.72 against the limit of 2.0. A noisier browser would have names refused that
  are read today. At a simulated noise of 1.0, 80% to 87% of names are read at normal size. With a limit of 2.4 one change within a letter got through.
- **Few real pictures.** Two shares at normal size, one character, one computer, one version of Chrome.
- **The edge beside a name's letters was not seen on Windows,** only beside the job's. If it differs there, names are refused, not read wrong.
- **The covers are drawn, not recorded.** They are plain rectangles; a patterned cover was not tried, apart from the hand.
- The branch `covered-bar-mac` changes other parts of `status_bar.py`.
