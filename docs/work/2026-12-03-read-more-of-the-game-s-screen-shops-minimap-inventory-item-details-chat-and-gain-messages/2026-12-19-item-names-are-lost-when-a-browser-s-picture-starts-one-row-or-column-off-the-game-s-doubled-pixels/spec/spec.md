# Spec: name items in a browser's picture that starts a row or a column off

Measured on 2026-12-19 from commit 9597eadd, before any code in `leafpeek/` changed.

## Decided by the orchestrator (2026-12-19)

Built as advised: the kept pictures as sent, only at the three starts that are off, with **26 and 17**. A wrong name is worse than none, and the few names given up under the mouse or a band are a fair price.

## Words used here

- **Start:** where the game's doubled pixels begin against the 2 x 2 blocks in which a browser sends colours. Lined up, a row off, a column off, or both off.
- **Kept picture:** one of the 100 item pictures that come with LeafPeek, in the game's exact colours.
- **As sent:** a kept picture turned into what Chrome would send at a given start.
- **Pixels off:** how many of the 288 compared pixels differ by more than 32 in some colour channel.
- **Band:** the dark cover over an item on cooldown.
- **Taken away:** an item's own picture is removed from the set, so that the item is unknown. Any name it then gets is wrong.
- **The two boar teeth:** Fire Boar's Tooth and Wild Boar Tooth. With one taken away, it is named as the other, in every way tried and today. This is known and accepted (`docs/items.md`), and it is
  left out of the counts of wrong names below.

## Advice

**Compare with the kept pictures as sent, at the three starts that are off, with a limit of 26 pixels off (17 under a band).** Lined-up pictures keep today's rule unchanged.

- Every recorded name that any way can read is read at every start: 188 unread of 12,433, instead of 950 to 1,535.
- No wrong name with Chrome's colours in any test. Today's rule has 3 in the same tests.
- The real row-off picture gives 15 names instead of 11.
- It costs about 2 ms more for a picture, and about 42 ms once for each start that occurs.

**What it gives up:** a few names that today's rule gives when the mouse covers part of the item or a band lies over it (Measurement 4). It gains far more of the same kind.

**The choice was** 26 and 17, or today's limits of 30 and 20. The latter loses almost nothing that is read today, but gave one new wrong name: an unknown Silver Ore partly under the mouse was named Iron
Ore, 4 times in 145,200 slots. I advised 26 and 17, since a wrong name is worse than none.

## Capability changes

- Changed: `reading/inventory`. From a browser, items are named as well when the picture starts a row or a column off as when it is lined up.

## Problem

1. `leafpeek/tables/items.py:332` (`nearest`) compares a slot with the game's exact pictures. A row or a column off, two game pixels share a colour block, so an item's own picture no longer looks like
   itself.
2. `SAME` (`items.py:298`) allows 30 pixels off. Above it there is no name. `SAME_UNDER` (`items.py:302`) allows 20 under a band.
3. The engine knows the start (`leafpeek/engine/analysis.py:186` is after it is found, and each `ReadArea` holds `down` and `across`), but the naming is never told.

Real Chrome did this in 2 of 34 pictures at double size, both a row off.

## Goals

- At each start that is off, name every item that is named when lined up.
- Name no item wrongly that is not named wrongly today.
- Leave LeafPeek's own capture, and lined-up pictures, exactly as they are.

## Non-goals

- **Lined-up pictures.** As sent would add 3 recorded names of 12,433 there (The Green Relaxer). Changing the common case for that is not worth it.
- **The inventory at normal size.** It is not supported. The start is not known there, so today's rule stays.
- **The two boar teeth**, and items without a kept picture (Meba, Bronze Aroa Boots). These are the 188 names still unread.
- **Shops, messages and the status bar.** They do not use the kept pictures: `nearest` is called only from `leafpeek/builtin/inventory.py:85` and, through it, `leafpeek/engine/learning.py:197`.
- **Other browsers' colours.** See Risks.

## Design

**The pictures as sent** are worked out from the kept ones the first time a start is met, and then kept. The same goes for their darkened copies, used under a band. Darkening a picture that is already
as sent is near enough to sending a darkened one: all band numbers below were measured that way.

**Learned pictures** (`leafpeek/tables/seen.py:239`) get the same treatment. When more items are learned, only the new pictures are worked out. Otherwise exact and as-sent pictures would be compared in one
contest.

**The start reaches the naming** as an argument. The inventory's reader gets it from the engine's note about the picture being read (`leafpeek/extend.py:55`, not part of the plugin interface).
`name_learned` gets it from the area it already has. Without a start, at normal size, and lined up, the exact pictures and today's limits are used.

**The limits** for the starts that are off are two numbers of their own beside `SAME` and `SAME_UNDER`. `OFF` and `GAP` stay the same for all.

**The check for the mouse** (`inventory.py:77`, `under_hand`) compares with the picture as sent too.

**The tests keep their own copy** of how Chrome sends colours (`tests/chrome_like.py`). If the product's copy were used to make the tests' pictures, a mistake in it would not show.

## Acceptance criteria

1. Without `browser=True`, and for a browser's picture that is lined up or at normal size, the naming uses the same pictures and limits as before. A test shows that no picture as sent is made there.
2. For the 100 kept pictures at each start that is off, with no noise and with noise 2 and seeds 1 to 6, at least 686 of 700 are named and none wrongly.
3. Under a band from rows 1 to 18, at least 3,400 of 3,600 are named at each start that is off, and none wrongly.
4. With each item's own picture taken away, only the two boar teeth get a name, at every start, plain and under a band.
5. Green Hawkeye, which is not shipped, gets no name at any start, plain or under a band.
6. In the owner's share `20261206-101629`, picture 001 gives the same 15 names as picture 005, in the same places. Skipped without the owner's pictures.
7. All 25 real pictures with an open inventory keep every name they give today.
8. A learned picture names its item at each start that is off, and one learned while `browser-app` runs does so in the next picture.
9. The numbers in `tests/test_browser_cooldown.py` (`NAMED`) and the comment at `items.py:293` say what is true after the change.
10. `docs/items.md` describes the rule, and the capability's record and a release note are updated.

Each new test is seen failing without the change.

## Risks

- **The limits 26 and 17 were chosen after seeing the wrong names**, on the same pictures. The nearest wrong name seen is at 30 pixels off without a band and at 23 under one, so 4 and 6 pixels are left.
- **Little real material.** One real picture of an inventory is a row off. None is a column off or both: those are simulated.
- **A browser that averages a block's two columns**, unlike Chrome on a Mac. The way still names 96 to 98 of 100, against 83 to 89 today. Both off, an unknown Iron Ore is named Silver Ore in 2 of 7
  runs; today's rule does so in all 7. Chrome on Windows was not checked.
- **If Chrome changes how it sends colours**, the pictures as sent become wrong ones. Names would then be lost again. The test on the real picture cannot notice that, as it is an old picture.
- **An unknown item that looks like a kept one** can still be named as it, as today (`docs/items.md`, "A known limit").

## Measurements

The pictures are made by `tests/chrome_like.py`. My copy of today's rule gave the same answer as LeafPeek's code in all 2,000 slots compared, and the same numbers as the earlier spec.

In the tables, "SAME 40" allows 40 pixels off at the starts that are off, and 27 under a band (50: 33, 60: 40). "Edges left out" skips the pixels where the kept picture's colour changes sharply. "As sent, 30" keeps
today's limits.

### Measurement 1: where the names are lost

| | Lined up | A row off | A column off | Both off |
|---|---|---|---|---|
| Kept pictures unnamed, of 100, no noise | 4 | 13 | 13 | 19 |
| refused by `SAME` | 2 | 11 | 11 | 17 |
| refused by `GAP` (the two teeth) | 2 | 2 | 2 | 2 |
| Recorded names unread, of 12,433 | 191 | 950 | 1,049 | 1,535 |
| refused by `SAME` | 96 | 855 | 954 | 1,440 |
| refused by `GAP` | 95 | 95 | 95 | 95 |
| Under a band, unnamed, of 3,600 | 315 | 881 | 918 | 1,161 |
| refused by `SAME_UNDER` | 205 | 752 | 798 | 1,031 |
| refused by `GAP` | 78 | 97 | 88 | 98 |
| no band found, refused by `SAME` | 32 | 32 | 32 | 32 |

So the limit on pixels off causes all of the extra loss without a band, and nearly all of it under one. The recordings hold 628 different inventory windows.

### Measurement 2: names read, for each way

Each cell: a row off / a column off / both off. Lined up, every way but one is today's rule.

| Way | Recorded names unread, of 12,433 | Kept pictures named, of 700 | Under a band, of 3,600 |
|---|---|---|---|
| Today | 950 / 1,049 / 1,535 | 609 / 600 / 560 | 2,719 / 2,682 / 2,439 |
| **As sent, 26 and 17** | **188 / 188 / 188** | **686 / 686 / 686** | **3,430 / 3,434 / 3,432** |
| As sent, 30 and 20 | 188 / 188 / 188 | 686 / 686 / 686 | 3,440 / 3,443 / 3,436 |
| SAME 40 | 221 / 307 / 880 | 659 / 644 / 607 | 2,988 / 2,985 / 2,687 |
| SAME 50 | 191 / 232 / 507 | 672 / 665 / 644 | 3,131 / 3,155 / 2,960 |
| SAME 60 | 191 / 214 / 500 | 679 / 673 / 651 | 3,323 / 3,313 / 3,116 |
| Edges left out | 653 / 653 / 653 | 665 / 665 / 665 | 3,316 / 3,326 / 3,315 |

The 700 are the 100 pictures once without noise and six times with it. The 3,600 are 18 rows, with and without noise; the row for 26 and 17 comes from a second run with other noise.

As sent at lined-up pictures too would give 188 instead of 191, 686 instead of 672, and 3,439 instead of 3,285.

### Measurement 3: wrong names, for each way

Each cell: a row off / a column off / both off, without the two boar teeth.

| Way | Known item, under a band, of 3,600 | Taken away, plain, of 700 | Taken away, under a band, of 3,600 |
|---|---|---|---|
| Today | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| **As sent, 26 and 17** | **0 / 0 / 0** | **0 / 0 / 0** | **0 / 0 / 0** |
| As sent, 30 and 20 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| SAME 40 | 0 / 0 / 0 | 7 / 0 / 7 | 4 / 1 / 23 |
| SAME 50 | 1 / 0 / 4 | 7 / 2 / 7 | 33 / 7 / 35 |
| SAME 60 | 4 / 2 / 6 | 21 / 21 / 21 | 44 / 36 / 44 |
| Edges left out | 12 / 12 / 12 | 15 / 7 / 7 | 155 / 129 / 128 |

No way names a known, uncovered item wrongly without a band, and none does in the recordings. In the second run, with other noise, an unknown Iron Ore under a band was named Silver Ore once, both off, by today's
rule and by as sent with 30 and 20. With 26 and 17 it was not.

**Which names were wrong:**

- SAME 40 and 50: Iron Ore as Silver Ore.
- SAME 60: the same, Sapphire Ore as Diamond Ore, and Return Scroll - Nearest Town as Return Scroll to Kerning City.
- Edges left out, known: both boar teeth as Pumpkin Piece. Taken away: 37 different items under a band, as The Green Relaxer, Opal Ore or Pumpkin Piece. Plain: Scimitar and Slime Bubble as The Green Relaxer, and Sapphire Ore as Opal Ore.

**Partly under the mouse**, 9,000 slots at each of the three starts that are off, all three together:

- Known items: edges left out names 10 wrongly (Scimitar and Slime Bubble as The Green Relaxer); no other way names any.
- Taken away: SAME 40 gives 97 wrong names and SAME 50 gives 111, all Iron Ore as Silver Ore. SAME 60 gives 487, and edges left out 296.
- Today and as sent: Measurement 4, with more slots.

**Items that LeafPeek does not ship.** The owner's 113 learned pictures and Green Hawkeye, compared with the shipped pictures alone, plain and under a band from six rows, with and without noise:

- Today, and as sent with either pair of limits: no wrong name.
- SAME 40, 50 and 60: Green Hawkeye as Blue Hawkeye.
- Edges left out: the same; one unnamed picture, Ice Wand and Opal as The Green Relaxer; and Steel Fingerless Gloves as Pumpkin Piece.

**Shipped and learned pictures together, each taken away in turn:** today and as sent, only the two teeth.
SAME 40 adds Iron Ore as Silver Ore and Green Hawkeye as Blue Hawkeye, SAME 50 also Blue as Green, and SAME 60 also Elixir and Mana Elixir as each other and Battle Bow as Composite Bow.
Edges left out adds both Hawkeyes as each other and Mana Elixir as Elixir.

### Measurement 4: the limit for the pictures as sent

Compared with today's rule slot by slot. "Lost" is a name that today's rule gives and this one does not. Each cell: a row off / a column off / both off.

| | Today | 30 and 20 | 26 and 17 | 20 and 14 |
|---|---|---|---|---|
| Recorded names lost | | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| Kept pictures lost | | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| Under a band, lost, of 3,600 | | 0 / 0 / 0 | 4 / 2 / 1 | 8 / 4 / 4 |
| Partly under the mouse, named, of 48,400 | 27,632 / 26,968 / 25,059 | 32,598 / 32,518 / 32,591 | 32,344 / 32,323 / 32,333 | 30,939 / 30,861 / 30,902 |
| the same, lost | | 0 / 4 / 9 | 102 / 65 / 71 | 906 / 768 / 673 |
| the same, taken away and named wrongly | 2 / 0 / 0 | 2 / 0 / 4 | 0 / 0 / 0 | 0 / 0 / 0 |

- The wrong names under the mouse: Iron Ore as Silver Ore (2, today and with 30), and Silver Ore as Iron Ore (4, new with 30).
- No name changed from one item to another, with any limit.
- **Slots that the recorded pixels leave without a name** (4,077, mostly covered a little): 51 / 53 / 46 are named today, and 70 / 73 / 70 with 26 and 17; of today's, 4 / 3 / 3 are lost. All but 2 or 3 of the
  names agree with a recorded picture near by. Those were looked at and are right: Return Scroll to My Home, Leaf and Iron Ore.

**How near a wrong name comes**, as sent, at the starts that are off, with shipped and learned pictures together. An item's own picture is 0 pixels off without a band. The nearest wrong name is at 33 without a cover, at 30
partly under the mouse, and at 23 under a band. All three are Iron Ore and Silver Ore.

### Measurement 5: the real pictures

50 browser pictures are in the data folder's `browser-check`, and 25 show an open inventory: 22 at double size lined up, 1 a row off, 2 at normal size.

- **A row off, `20261206-101629/001`:** 11 names today and 15 as sent, with either pair of limits. The four are Blood Avarice twice and Forked Dagger twice. All 15 are what the lined-up picture 005 gives in the
  same places. Three more items have no name in either picture.
- **The other share a row off, `20261205-170652/001`,** has no open inventory, so it says nothing about names.
- **The other 24:** nothing changes.
- SAME 40, 50 and 60 and edges left out also give the 15. The real pictures alone do not tell the ways apart.

### Measurement 6: cost

Taken last, one process, old and new in turns, after the other branch's test run had ended. A system program of the Mac was using one processor core meanwhile. LeafPeek's own code read the real picture that is a row off, with the
pictures it compares with replaced in memory.

| | Today | As sent, 26 and 17 |
|---|---|---|
| The inventory's window, middle of 41 | 23.4 ms | 25.5 ms |
| The whole picture, middle of 15 | 96.6 ms | 98.8 ms |

- The times were not agreed with the other agent measuring that day, so they may have disturbed each other. They were not taken again: the code built compares the same number of pictures of the same size.
- The comparison itself is the same work. I did not look into where the 2 ms come from; four more items are named, and their counts read.
- **Once for each start:** 19 ms for the 100 shipped pictures, and 23 ms for 113 learned ones.
- **Memory for one start:** 0.6 MB for the shipped pictures with their darkened copies, and 0.7 MB for 113 learned ones. All three starts that are off: 3.9 MB. All four, if lined up were added: 5.2 MB.

### How it was measured

With scripts outside the repository, in a temporary folder that can be emptied. Whole frames were not kept, and no player's name is in this document.

## QA plan (text to post as a comment)

> QA plan
>
> One change: when you share the game from a browser, items in the inventory are named also when the shared picture starts one row or column off.
>
> Scenario: share the game from Chrome on the Mac at 2560 x 1440 with the inventory open, and stop and start the share several times. Expected: the same items are named every time, and none wrongly. Which
> start a share gets cannot be chosen, so a lined-up share only confirms that nothing changed.
>
> Confirm that nothing changed: LeafPeek's own capture names the same items as before.
>
> Needed: Chrome on the Mac and the game. Not tested: Chrome on Windows, other browsers, the game at normal size, and a real share that starts a column off.
