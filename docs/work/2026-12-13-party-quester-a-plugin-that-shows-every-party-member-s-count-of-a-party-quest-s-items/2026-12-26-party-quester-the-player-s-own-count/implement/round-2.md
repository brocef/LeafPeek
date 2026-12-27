# Implement round 2

Branch `party-quester`, after two reviews of the code at `e22ba299`: one of the reading, one of the plugin. Not merged.

## What was found and done

Each finding was checked against the code first. None was wrong.

| Finding | What was done |
|---|---|
| Reading 1: from a browser, a look-alike above the hidden item gets the item's name | **Fixed.** What a slot showed before says only that it can be the item, never that it is not |
| Reading 2: the same in the game's own pictures, also in 0.2.0 | **Fixed,** with the same rule |
| Reading 3: four rules that no test noticed | **A test for each.** All four are needed |
| Plugin 1: a look-alike hidden in the first look after reopening | **Fixed.** Coming back lasts until every place has read once. What the mouse named since then stays |
| Plugin 2: a number that reads is shown as old at 1 picture a second | **Fixed.** No age while it is of the newest picture, for up to 3 seconds. The 1 second for a number out of sight has a test too |
| Plugin 3: the number of the item that lay there before | **Fixed.** Only a number read since the mouse named the item counts |
| Plugin 4: one picture without the inventory counts as closing it | **Left,** and named in the capability's gaps. See below |
| Plugin 5 to 7: false words | **Corrected,** also in `tests/test_same_drawings.py` and in the design |
| Plugin 8: two rules that no test noticed | **A test for each.** Both are needed |

**The test of reading 2 that failed with the suggested fix** failed in its last line, as the reviewer said. That line expected the picture from before to be trusted, so it was changed.

## What the suggested fixes missed

- **A right name would have been lost.** The hand reaches some rows above the place it points at. An unknown item above the dust would then have counted as hidden. A slot now counts as hidden only when the hand lies over the part by which items are told apart.
- **In the game's own pictures the name was often lost already:** one picture of the hand before the description came replaced the picture remembered of the slot. Now the one from before is kept.
- **Half of a swap was counted.** With the hand on one of the two places, the other showed the look-alike's number as the dust's. Neither review names this. It was found by playing random courses through `Etc`. The number from before now stays, with its age, until the places that look the same have read.
- **A swap with a place that had never read** since the tab came into sight was not noticed. It is now.

## What was refused, and why

**A short wait before a missing inventory counts as closed** (plugin 4). A real closing within that time would count as none. If a look-alike took the item's place meanwhile, with another one in the tab, its number would be counted. A window that is dragged would also hide its title for longer than such a wait. That the hand on the title causes this was traced in the code, never seen.

## What it costs

- **From a browser the card often says "move the mouse off it"** after pointing, where it showed the number seen before.
- **While the mouse rests on a look-alike,** newly picked up dust shows only once the mouse is away.
- **With a closed hand on the top row of a slot** and an unknown item above it, no name is given, since a closed hand can carry an item.

## What was run, on the Mac

- **The near tests, once together:** 1687 passed, 1 skipped (it can run only on Windows). `tests/test_reader_in_browser.py` ran. Three timing tests were left out, as in every parallel run.
- **The hand at 4,224 places** over a hidden dust with a Pollen above it, from a browser: the Pollen got the wrong name at 1,608 of them, and now at none.
- **The name at 231 places for each of 8 cases, before and after,** in both kinds of pictures: no wrong name is left (129 of 231 in the game's own, 90 from a browser). From a browser 7 names of 231 are lost in one case (the closed hand above). In the game's own pictures 102 became 224 to 231 where the dust had been seen before.
- **6,000 random courses of play:** 3 looks with a wrong number, all of the third kind that the spec's risks name. With the code before, 3,000 of the same courses gave 125.
- **Each new rule was broken on purpose:** a test failed each time.
- **Criterion 4 again:** the 208 recorded pictures read exactly as after round 1, and as before it but for `could_be` and the number beside it.
- `leafpeek check-rules leafpeek/` exits 0. `tcw validate`: no errors.
- **Not run:** the whole suite, the timing tests, anything on Windows, and the website's own tests.

## Open

- **Coupon's and Pass's pictures** still wait for the owner.
- **Three wrong numbers stay possible,** as the spec's risks say.
