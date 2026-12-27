# Implement round 3

Branch `party-quester`, after a second review of the code at `8e656687`. Not merged.

## What was found and done

Each finding was checked first. None was wrong.

| Finding | What was done |
|---|---|
| 1: after a pointing with the scroll bar covered, a look-alike's number counted | **Fixed** |
| 2: the same when the tab was opened with the mouse on the dust and the look-alike hidden | **Fixed,** with the same rule |
| 3: the spec's third risk was too narrow | **Corrected.** The risks now name five cases, each played on the plugin |
| 4: a look-alike that stays covered leaves "move the mouse off it" standing | **Named** in the capability's gaps, the spec and the guide |
| 5: a description with a maker's line, above another item | **Checked, no code changed.** See below |

## One rule in place of several

**A new number counts only from a look in which every place that can be the item reads, and the mouse hides no slot.** Until then the number from before stays, with its age. A number that is the same as before stays current.

**A change is now one span of time,** from the last look in which the place read to the one in which it shows something else. The first number of a place is a change too. When the dust's place and one that looks the same can have changed at once, the card asks again.

**What this made needless** in `stacks.py`: the fields `replaced`, `unseen`, `before` and `its_own`, and a special case when the mouse names a second place.

**A slot that never reads is not waited for** unless the mouse hides it. The reader tells the two apart (`covered`), and a description in sight counts as hiding.

## What it costs

- **Whoever opens the tab with the mouse already on the dust,** while a look-alike is hidden, points once more. Without a look-alike nothing changes.
- **While the mouse rests on any slot,** newly picked up dust does not show. Before, only a hidden look-alike held it back.
- **In LeafPeek's own pictures** the number no longer shows while the mouse is still on the dust, but as soon as it is away.
- **The card now says** "move the mouse off the inventory", since moving it to the next slot is not enough.

## What was run, on the Mac

- **The four test files** (the plugin, its reading, shared pictures, same drawings): 312 passed, none skipped.
- **Random courses of play,** 3,000 with the bar always readable and 3,000 with it covered in 3 of 10 looks, 82,893 looks each:

| | Looks with a wrong number before | Now |
|---|---|---|
| Bar readable | 16, in 10 courses | 3, in 1 course |
| Bar covered at times | 52, in 18 courses | 4, in 1 course |

- **Which risk each one is:** the 3 are "there and back", the 4 are "on to a third place".
- **Looks with a number** fell from 18,780 to 14,121, and from 17,936 to 12,003. In these courses the hand hides a slot in most looks, far more than in play.
- **Each part of the rule was broken on purpose:** a test failed each time. One more condition that no test could notice was taken out.
- `leafpeek check-rules leafpeek/` exits 0. `tcw validate`: no errors.
- **Not run:** the whole suite, the timing tests, anything on Windows, and the website's own tests.

## The maker's line (finding 5)

**Only equipment, as far as recorded.** Of 8,504 recorded pictures, 1,128 descriptions could be looked at. The line stood in 10 of 524 of equipment, and in none of 604 of other items, 157 of them from the Etc tab. So it does not concern this plugin.

## Open

- **Coupon's and Pass's pictures** still wait for the owner.
- **Five wrong numbers stay possible,** as the spec's risks say.

## After the last review and the full run on the Mac

- **The last review** found both wrong numbers gone, no protection lost, and one sentence that did not help once the inventory was closed. The card now says "open the Etc tab with the mouse off the inventory, so that its number can be read", with a test. The fifth risk now also names an item under a description whose name does not read.
- **The full run at `dc4fac28`:** 19,493 passed, 12 failed, 259 skipped; timing 152 passed, 2 skipped. All 12 were in tests that did not know of this change: ten stored readings without the new, empty `could_be` (every other field was the same), one that expected each plugin to be on, and one file read that did not name its encoding. All are mended and pass.
