# Spec: tell a covered job or name from a browser's colour noise

Written 2026-12-19, and changed the same day after the decision and a review by Codex ("Decision").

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

- The inventory and shops at normal size, and other browsers.
- Names covered by something of nearly the bar's own colour (see "What is left").
- Correcting `browser_like` for the other readers' tests. That needs an item of its own.

## Design

Only when `from_browser()` is true, in `_text_ink` and the three readers that use it:

1. **Column 0 is judged by brightness alone.** Its brightness must be within `STEADY` of its row's middle; its colour is not compared. Text starts at
   column 4, so no letter is there. All other columns keep today's check.
2. **The letters' edge must show (names only).** The game draws one fixed colour, (69, 62, 56), on every pixel directly above, below or beside a
   letter, and plain bar at the corners. Each pixel that is not letter must be within 2.0 in brightness of what is expected there: the edge beside a
   letter, the bar elsewhere. A picture that is darker as a whole is allowed for. How much darker is taken from the average brightness of the
   bar's plain pixels, not from single steps of colour (added 2026-12-19, see "The bar on Windows").
3. **The bar's tint must show (names only).** Red less blue within 3 of the bar's own, from column 2 on, at least 2 columns and 1 row from a letter.

Step 2 works because a cover that hides part of a letter also hides that letter's edge, or leaves an edge with no letter. The edge is about 5 steps
brighter than the bar, so one plain colour cannot pass for both. Chrome keeps brightness for every pixel, so it does not matter where the blocks start.

The edge was the same in all 16 recorded status bars, and beside the job's letters in the two Windows test pictures (180 of 180 pixels each).

**The bar on Windows** (added 2026-12-19; measured by the Windows session on 33 pictures from 11 recordings, 9 at normal size and 24 at double size):

- All 10,593 pixels directly above, below or beside a name's letter are exactly (69, 62, 56).
- None of the 2,640 pixels that only touch a corner has that colour; all are plain bar.
- The plain bar mixes (62, 57, 49) and (63, 58, 49) in every row. With the first version of step 2 about a quarter of drawn names were refused on such a bar
  at double size: one step of colour made the picture count as 1.6% darker, so the edge was expected a step too dark. With the average, all are read.
- With the final code, 90 drawn names in six mixes of the two colours, at all four block starts, use up to 1.58 of the 2.0 in brightness at normal size and
  1.72 at double size, and up to 2.89 of the 3 in tint at both. A test covers the same mixes, starts and sizes.

**The job needs only step 1.** No rectangle that hides or adds ink turns one of the 23 jobs into another. Other shapes were not tried, apart from the
pointer's hand over names.

**What step 1 newly accepts:** a narrow cover over column 0 alone, with the bar's brightness and another tint. It hides no letter.

### Why not the patch averages the request suggests

They address noise, and the cause is one column. Step 1 alone is also not enough: it lets through as many wrong names on an odd start as today's check
does on an even one.

## Measurements

Every number on the new rule in this section was measured again on 2026-12-19 with the code of commit 3118d614, which is the final code. "Today" is the
check before the branch. Half of the covers in the table lie on a bar that mixes two colours as on Windows.

### Names gained

- All 7 refused real pictures are read, job and name. No real picture that is read today is lost.
- Of 582 drawn names (3 to 12 letters), today's check reads none on an odd start at normal size. The new rule reads all 582 at each start without added
  noise, which is how the real pictures look, and 565 to 573 with half a step of noise.

### Wrong names

Every rectangle that leaves the ink of another readable name was listed: 9,109 covers over 182 three-letter names, from 1 row or column up. They were
painted in random colours, mostly greys near the bar's brightness and colours near the bar, and sent through the fitted model, half of them with half a
step of noise.

**These numbers are no rate for real play.** The covers were chosen because they leave a readable wrong name, and most have nearly the bar's colour.

The last column is the paired count: the same picture is refused by today's check and read with a wrong name by steps 1 to 3.

| Size | Blocks start on | Covers tried | Wrong today | Wrong with steps 1 to 3 | Refused today, wrong with steps 1 to 3 |
|---|---|---|---|---|---|
| normal | even column, even row | 136,635 | 4,404 | 120 | 4 |
| normal | even column, odd row | 136,635 | 4,338 | 134 | 0 |
| normal | odd column, even row | 136,635 | 11 | 106 | 106 |
| normal | odd column, odd row | 136,635 | 18 | 125 | 125 |
| double | even column, even row | 64,000 | 2,384 | 83 | 0 |
| double | even column, odd row | 60,000 | 2,382 | 49 | 0 |
| double | odd column, even row | 64,000 | 2,216 | 80 | 17 |
| double | odd column, odd row | 60,000 | 2,157 | 50 | 5 |
| all | | 794,540 | 17,910 | 747 | 257 |

The same code with other random covers gave 678 wrong names, 232 of them refused before, so these counts move by about a tenth from run to run.

- **Today's check already gives wrong names in a browser's pictures** when the blocks start on an even column: a thin grey cover loses half its colour
  difference. With the top 2 rows under a plain grey (56, 56, 56), "hana" is read as "nana" today, and "hero" as "nero".
- **The pointer's hand,** a sample of its forms at every place over the name (226,800 placements at normal size, 45,360 at double): no wrong name, today or
  with steps 1 to 3.
- **The first letter hidden from the left,** by covers from column 0 over 1 to 39 columns: over the full height none leaves the ink of another name or job.
  Of 120,920 covered pictures, some of them covered over part of the height only, 10,803 give a wrong name today, 21,089 with step 1 alone, and none with
  steps 1 to 3.
- `character_name_folded` is the value measured throughout. `character_name` uses the same check and refuses more.

### What is left

Nearly every wrong name left is of one kind: whole letters at the end of the name hidden by a cover whose colour is within 5 steps of the bar's own.
LeafPeek's own capture accepts all but 17 of the 747, because such a cover looks like an empty bar.

**"l" read as "i" can still happen, in a picture with noise.** One pixel, the gap under the dot, tells the two apart when one row is hidden. All with the code of
commit 3118d614:

- One of the 747 wrong names above is such a case, with half a step of noise added.
- A search over only the covers that change a letter other than by hiding the end found none among 70,480 pictures at normal size and 44,050 at double size. An
  earlier one found 2 among 294,254 at normal size, both read with that wrong name before as well.
- Without added noise, which is how the real Chrome pictures look, none of 116,961 covers aimed at this pair passed. The nearest was 2.27 off at normal size
  and 2.16 at double size, against the limit of 2.0.

What was tried is plain rectangles and the pointer's hand. Covers of other shapes and patterned covers were not.

## Decision

The choices were:

- **A:** steps 1 to 3.
- **B:** steps 2 and 3 without step 1. Most of today's wrong names go, and a share with an odd start stays unread.
- **C:** step 1 for the job only, and the name as today.
- **D:** close the item.

**Decided 2026-12-19 by the orchestrator: A,** for a browser's pictures only.

- **Codex advised B:** keep today's check and add steps 2 and 3, because A lets in names that today's check refuses (the paired count above).
- **The orchestrator's reason for A:** the condition was meant to keep out new kinds of wrong names. What is left needs a cover that matches the bar within 2
  steps of brightness and 3 of tint, which is stricter than what LeafPeek's own capture accepts.
- **A limit of that reason, found afterwards:** the 2 and 3 steps hold for the picture Chrome sends. A cover one row high loses about half of its tint on the
  way, so in the game it can differ by up to about twice as much, and the own capture refuses a few such covers (17 of the 747 above).

Step 1 for the names is a commit of its own, so that it can be left out without the rest (choice B, with the job read). An independent reviewer judged it on
2026-12-19: keep it, and merge it only together with commit 3118d614.

## Acceptance criteria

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

- **The margins are small, and smallest on Windows.** Real pictures from the Mac use up to 1.46 of the 2.0 in brightness and 1.07 of the 3 in tint. Drawn names on
  the mixed bar of Windows use up to 1.72 and 2.89. A noisier browser would have names refused that are read today.
- **On the mixed bar a little noise is enough.** 90 drawn names, each in three random mixes, at normal size, the range over the four block starts:

  | Added noise, in steps | 0 | 0.1 | 0.2 | 0.3 | 0.4 | 0.5 | 1.0 |
  |---|---|---|---|---|---|---|---|
  | Read, mixed bar | 100% | 75 to 94% | 95 to 97% | 96 to 99% | 68 to 91% | 43 to 74% | 1 to 6% |
  | Read, one colour as on the Mac | 100% | 83 to 88% | 80 to 84% | 80 to 83% | 87 to 92% | 97 to 99% | 43 to 58% |

  On an even start today's check reads all of them up to half a step. At double size 87% or more are read on the mixed bar up to half a step. The independent review
  found 37 to 58 of 90 read at half a step, and 82 or more up to 0.4; here 0.1 and 0.4 steps are worse than that. The order is uneven because what counts is which
  way a value is rounded. No picture of a normal-size interface from Chrome on Windows exists yet.
- **The tint limit of 3 is just under what rounding gives.** The names refused on the bar of one colour up to half a step are at most 3.04 off in tint. A limit of 3.1
  reads all of them up to half a step, and lets through 791 wrong names in place of 747 in the table above (274 refused before, in place of 257). On the mixed bar
  it changes little, since the brightness refuses most there. Not changed; the trial on Windows should decide.
- **Few real pictures.** Two shares at normal size, one character, one computer, one version of Chrome.
- **A browser's picture that is darker as a whole** can have a name refused that is read today: rounding moves the tint by up to 3.5 there, against the limit
  of 3. None was recorded from a browser. A limit of 4 was measured and lets through about 40% more wrong names (1,050 in place of 747).
- **Real browser pictures from Windows** have not been through the new code yet. The edge of the letters there is known to be the same; what is open is how much
  of the limits Chrome's pictures use there. A trial on 240 of them is to come (implement round).
- **The covers are drawn, not recorded.**
- The branch `covered-bar-mac` changes other parts of `status_bar.py`.
