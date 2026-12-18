# Implement round 1

The work is on the branch `worktree-agent-a4e3d4d0fda4ac0c8`, in the worktree `.claude/worktrees/agent-a4e3d4d0fda4ac0c8`, after
`main` at eee458b3. It is not merged. This is the first round, so it answers no rejection. It applies the six build instructions of
the plan review (comment 20261218T143304Z).

## What was done, step by step

1. **A slot says whether it is covered.** `Slot.covered`, `inventory.unnamed`, and the Debugger's and the example's three texts. The
   frame's colour and the shadow test moved to `slots`. The generated test window is drawn in the real frame's colour.
2. **Learned pictures are read without changing anything.** `LearnedPictures` in `leafpeek/tables/seen.py`.
3. **Shipped and learned pictures are compared together.** `items.nearest(slot, learned)`, `learning.name_learned`, and
   `extend._reading_as`, which `analyse` uses too.
4. **The engine, the host and browser-app use it.** `Engine(learned=)`, `Host(learned=)`; `host_for` names `<data folder>/items`.
   `leafpeek/host/process.py` is not changed.
5. **Real slots.** `tests/fixtures/browser-learned/`: nine cropped slots, the seven learned pictures they match, and `crops.json`.
   Looked at before they were committed: items and counts only.
6. **Documents and records.** `docs/items.md`, `design.md`, `compatibility.md`, `displays.md`, `plugins.md`, `README.md`, a release
   note, and the capability records `reading/inventory`, `reading/learned-items` and `tools/overlay`. The taxonomy does not change.

## Test results

- Whole suite, on the final code (241b9cc7): 4715 passed, 112 skipped, in 13 minutes.
- `leafpeek check-rules leafpeek/` exits 0. `tcw validate`: 0 errors, 0 warnings.
- Not run: the suite on Windows (plan step 7), and the tests that need the running game.

## Rules taken out on purpose

Each of these 25 was removed from a copy of the final code, and at least one test then failed.

- **No wrong name** (10): the gap to the next picture; a learned picture without a name; an item mostly under the hand; a count under
  the hand; an exact picture keeps its name; pictures under a cooldown, and looking for that band by the exact rules; a file that is
  not the picture its name says; only pictures shipped as files are left out; a shared picture has no name.
- **browser-app only reads** (4): a damaged list is not moved; a failed read is tried again; browser-app does not learn into the main
  folder; browser-app names the folder.
- **Other hosts and the game's own capture** (4): a host uses no folder it was not told of; learned pictures are for a browser's
  pictures only, in the naming step and in the engine; an error does not stop the reading.
- **`covered`** (7): the hand over the slot; half of each side; the tolerance of 5; every pixel of the frame; the slot's background;
  the hand's colours; none once named.

At first three of them made no test fail: the count under the hand, the tolerance of 5, and every pixel of the frame. The tests were
at fault, and were extended.

## Measurements with the finished code

- **Evidence picture** (criteria 1 and 2): 18 Amethyst 7, 19 Aquamarine 14, 20 Emerald 13, 21 Lupin Doll 200, 30 Processed Leather 37.
  Slots 7, 17, 22 and 23 have no name and are in plain view. The other 21 slots are the same with and without the learned folder.
- **The wider check**, 49 pictures and 1,285 filled slots: 1,104 named before, 1,156 now; no wrong name, none lost or changed.
- **The 40 recorded frames**, 116 slots with a picture LeafPeek does not know: 30 covered, 82 not certain, 4 in plain view, as in the
  spec. The 4 were looked at and are in plain view.
- **Time** (criterion 10), one 2560 × 1440 picture with 30 filled slots, median of 40, three times each in turn: 138 to 139 ms before,
  158 to 159 ms after, so about 20 ms more. Comparing 30 slots: 5.5 ms before, 4.2 ms now with all pictures. The owner's live
  session was running on the same computer.

## What the plan or spec got wrong

- **`covered` needed two more conditions** than the spec and the plan review gave. A window's blank body has the frame's own colour,
  so it passed for a slot in plain view; and a hand is smaller than a slot, so one of a form never recorded can lie inside the frame.
  The cost: an unknown item with the hand's colours says "unknown or covered" (about 24 of the 221 known pictures have them).
- **The time was over the limit at first**, 31 ms. The whole picture was halved again for one window, and the numbers of every picture
  were converted for every slot. Both were removed; 60,000 comparisons gave the same counts as the old way.
- **The plan did not name `tests/test_remembered_on_real_pictures.py`.** Its stored readings of ten real Windows crops lack the new
  field. `covered` was added to them and nothing else differed. Every slot they say is in plain view was looked at.
- `_hand_hides` became `hand_hides`, since the inventory's reader uses it now; one test that named it was changed.

The spec and the plan were changed to match.
