# Spec: Player shops: a dark strip over a seller's name no longer gives another name, and the records say that covered names are not read

Narrowed on 2026-12-22 after the review of 2026-12-21 (this item's comments). The first version proposed reading covered names. That is not built ("Why covered
names are not read").

## Capability changes

| Capability | Now | After | Why |
|---|---|---|---|
| `leafpeek.capabilities/reading/player-shops` | Partial | Partial | its Gaps say that a covered seller's name is not read, what covers it and how often; and how closely a dark cover is told from the box in a browser's pictures |
| `leafpeek.capabilities/plugins/market-analyzer` | Partial | Partial | its Gaps no longer say that no unreadable seller was seen; they say why some shops are not recorded, and about how many |

No taxonomy terms change.

## Problem

### Some names are covered

The names are ordinary. **Something is drawn over them.** The game draws the seller's character above the name box, and what the character holds or wears can
hang down over the name.

`_only` (`leafpeek/builtin/player_shop.py`) returns None when any pixel of the box is neither the name's white nor the box's blue. All 16 unread pictures of
2026-12-19 stop there, before any letter is looked at.

| Shop | Pictures unread | What is over the name |
|---|---|---|
| 1 | 3 of 3 | a bag over the top row, and a moving sparkle over two letters near the end |
| 2 | 4 of 4 | a moving sparkle: from 1 pixel above the letters to parts of 3 letters |
| 3 | 2 of 2 | the corner of a held weapon, over the top of the last letters |
| 4 | 1 of 7 | the mouse pointer; the other 6 pictures read |
| 5 | 6 of 6 | the same kind of weapon, over empty box right of the name; no letter is touched |

- None of the causes the request lists is there: no letter LeafPeek lacks, no I and l that cannot be told apart, no touching letters, no colour changed by the browser.
- The same shops would go unread in the game's own pictures, where the rule is the same and the colours must match exactly.
- 4 of the 64 sellers were never read, about 1 in 16. It depends on what the seller's character wears, not on the name.
- All 110 sellers known read when nothing covers them, in both sets of letters.
- The records say or imply otherwise: "none was seen in 1,404 recorded frames".

### A dark strip can give another name

In a browser's pictures the box's blue was taken within 6 in brightness and 40 in each channel. A strip of dark grey (50, 50, 50) passes both, so the name
counts as in plain view with part of a letter gone. "Tobble9" read "Tobbie9" and "Sunnyvale" read "Sunnyvaie", from both systems and at all four starts.

## Goals

1. In a browser's pictures such a strip leaves the seller unread.
2. Every seller read today still reads, and the same, in the real pictures and at every start in made ones.
3. The game's own pictures read exactly as before.
4. The records say what covers a name, that such shops are not recorded, and how many were left out on the evening measured.

## Non-goals

- Reading a covered name, or recording a shop whose seller is unread.
- Changing the limits for the title and the rows ("Titles and rows").
- Changing `visits.py`, `store.py`, or the form of the `player_shop` value.

## Design

### Closer limits for the box's blue

A grey as bright as the blue is 29 to 32 off it in colour. A browser mixes a thin strip's colour with the blue beside it, which brings it nearer. So the limits
must lie between that and what a true pixel shows.

| | Real pictures (479) | Made, every start | Before | Now | Room over real / made |
|---|---|---|---|---|---|
| Blue, brightness | 1.5 | 2.2 | 6 | 3 | 1.5 / 0.8 |
| Blue, each channel | 12 | 21 | 40 | 22 | 10 / 1 |
| White, brightness | 2.7 | 4.8 | 6 | 6 | 3.3 / 1.2 |
| White, each channel | 9 | 16 | 40 | 20 | 11 / 4 |

"Made" is 25 made-up names with both sets of letters, from both systems, at the four starts, in a real window's box, with up to 1 step of noise added (more than Chrome shows).

### What the limits were chosen from

- **2 and 16 for the blue, 4 and 12 for the white** (the first version's): right for the real pictures, all lined up. At a start that is off they lost nearly
  every seller: 10 of 10 names a column off, 3 to 7 of 10 a row off.
- **2.5 and 22**: as good against grey strips as 3 and 22, but with twice the noise nearly half the names were lost. With 3, 4 of 1,200 were.
- **3 and 24, or 28 in each channel**: more grey strips pass at the starts that are off.
- **Closer limits only where the picture is lined up**: the reader can learn the start, and 16 would also refuse strips tinted towards blue there. Not taken:
  another rule for covers that are nearly the box's blue, some of which pass 16 as well.

### What still passes

Of 31,700 random grey strips over a letter, 116 gave another name before and 3 do now: 0 where the picture is lined up, 1 a column off, 2 with both off. Every real
picture was lined up. A strip tinted towards the box's blue can still pass, as a cover of exactly that blue does in any picture.

### Titles and rows

- **Title:** black on white, so no dark strip hides a letter. Only a strip of the title's own white did, as in the game's own pictures.
- **Rows:** no strip turned a letter or digit into another that passed as a price or an item. A pale strip within 3 of the row's own colour can hide a price line's
  first digits, or a name's last word: "690 for 49 mesos" read "90 for 49 mesos", and once "Blue Moon Pants" read "Blue Moon". In five trials of 72,000 pale strips each, 4 to
  12 lines were wrong. Closer limits do not close it, since such a strip can be as near as true pixels are. For prices, the line could be checked to begin where the
  game begins it, as the title is. That is another change, for an item of its own.

## Why covered names are not read

The first version read a covered name when only one name fits what is in view. It was tried in a script and then reviewed.

- It read 3 of the 5 shops, and gave no wrong name on 22,954 covers cut from real characters.
- The review drew dark outlines filled with navy. A single name then fitted in 371 of 1,500, and **31 of those were wrong**: "Marbozz" read "Sarbozz".
- A stricter form gave none wrong there but lost shop 3, so it would gain about 2 shops in 100.
- In 8 of the 9 real pictures it read, another name differs by one certain pixel.
- A wrong seller stays in the records for good, invents a shop, and counts towards the 3 shops a usual price needs.

Other ways to record such a shop were weighed too. A partial name as its seller was rejected: the shop would be counted again at each visit. Recording its prices
with no seller is left for the owner to decide: it would serve market values only, and needs changes in three files.

## Acceptance criteria

Made-up names only.

1. "Tobble9" with row 1 of the box coloured (50, 50, 50) or (52, 52, 52) in columns 46 to 55, and "Sunnyvale" in columns 56 to 65, read None: with both sets of letters,
   from both systems, at the four starts. With the old limits each reads another name.
2. Nine made-up names in plain view, in a box with its white edge, all read in the same 16 ways.
3. `tools/measure_browser_player_shops.py` on the three folders `player-shops-20261219-*` counts 479 sellers, 490 titles and 1,701 rows, as before the change, and every
   whole reading is equal to the one before.
4. Every existing test of the player shop's and the Market Analyzer's files passes unchanged. The code changes only `_restored_lines`, which is used for a browser's pictures alone.
5. The two capability records, the comment above `SELLER`, `docs/design.md` and `docs/compatibility.md` say what covers a name, that such shops are not recorded, and that
   it was about 1 in 16 on the evening measured. A release note tells of the fix.
6. No file in the repository holds a real seller's name. `check-rules` and `tcw validate` pass.

## Risks

- **A start that is off has only been seen in made pictures of this window.** There the blue has 1 to spare in a channel. If real ones differ more, sellers go unread, never wrong.
- **A cover near the box's blue** cannot be seen, as before.
- **"1 in 16" rests on one evening** in the Free Market.

## QA plan

For the orchestrator to post; it replaces any earlier one.

- **Ordinary shops, and your own, shared from a browser at double size.** Expected: sellers read as before, and your own is still "Your shop".
- **A shop whose seller's character covers part of the name.** Expected: "A player's shop (seller not read)", and never another name. The shop is not recorded.
- **Needs:** the game open in the Free Market, shared from Chrome with the interface at double size.
- **Not tested by hand:** the dark strip itself, and Chrome on a Mac; the automated tests cover these.
