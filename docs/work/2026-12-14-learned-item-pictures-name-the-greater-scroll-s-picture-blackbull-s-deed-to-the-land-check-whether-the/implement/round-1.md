# Implement round 1

Branch `greater-scroll`, worktree `.claude/worktrees/greater-scroll`. Merging into main is left to whoever moves the item on.

## What was done

1. **Measured before.** The learner was replayed over all 7,193 pictures kept in the data folder: from nothing for each recording,
   from nothing over all of them, and from a copy of the owner's learned items. The owner's folder was only read.
2. **Tests first.** 24 cases failed without the fix: 22 slots were given the deed's name, `LearnedPictures` gave it too, and the
   picture tool wrote it into its table.
3. **`items.scroll_picture`** (leafpeek/tables/items.py) says whether a slot shows one of the four pictures that scrolls share.
4. **`SeenItems`** marks such a picture as shared and takes its name away when it reads the file, when it first keeps the picture
   and when it sees it again. **`LearnedPictures`** gives it no name and writes nothing.
5. **`tools/learn_pictures.py`** leaves such a picture out of the shipped table.
6. **Measured after**, with the same replay.

## Numbers

- 178,175 slots compared. 39 changed, all from "Blackbull's Deed to the Land" to no name, in 4 recordings, all in the replay
  that starts from the owner's learned items. Every one was looked at, and all 39 show the gold scroll.
- Names gained: 0. Names changed to another name: 0.
- Learned pictures with a name, from the owner's file: 89 before, 88 after. All four tiers' pictures are now marked as shared.

## Tests

- `test_learning`, `test_shop_shortened`, `test_inventory`, `test_tier_icons`, `test_items`: 324 passed, 46 skipped (they need
  recordings of the owner's that are no longer there).
- `test_curly_apostrophe`, `test_own_tree`, `test_tables`, `test_shop`: 208 passed.
- `check-rules` exits 0; `tcw validate` finds nothing. The whole suite was not run.

## What the plan or spec got wrong

- Nothing in the design. The first version of the tests took the kept tier crop for the whole scroll; it is only a part of it, so
  its fingerprint is not the game's. The tests of an already kept wrong name use the real Greater scroll from
  `tests/fixtures/tier-icons`; the tests of all four tiers use the crops, since only Greater and Intermediate have a real one there.
- `test_learning.py`'s new test of a lost picture file was not in the plan: the wrong name then goes away once the slot has been
  seen 3 times, not from the first picture.

## Records changed

- `docs/capabilities/reading/learned-items/description.md`, `docs/items.md`, `docs/design.md` (Learning), and a release note.

## Not settled

- Whether the deed really has the Greater scroll's picture was worked out, not seen (spec, "Was the deed paired wrongly?").
- The QA plan was not posted as a comment, since the builder may not; its text went to the orchestrator.
