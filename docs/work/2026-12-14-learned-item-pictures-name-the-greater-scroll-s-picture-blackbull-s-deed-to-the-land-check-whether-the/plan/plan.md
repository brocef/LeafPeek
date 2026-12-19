# Plan: an equipment scroll's picture is never given another item's name

All work is on branch `greater-scroll`, worktree `.claude/worktrees/greater-scroll`.

## Steps

1. **Measure before.** Replay the learner over every recorded picture: from nothing for each recording, from nothing over all of
   them, and from a copy of the owner's learned items. Done when the names and slots are saved outside the repository.
2. **Tests first**, in `tests/test_learning.py` and `tests/test_tier_icons.py`, for acceptance criteria 1 to 5 and 7. Done when
   each has failed for the reason it names. Criterion 5's is a guard and passes before and after.
3. **`leafpeek/tables/items.py`:** `scroll_picture`, from the pictures `icon_above` already compares with. Done when the tier
   tests pass.
4. **`leafpeek/tables/seen.py`:** `SeenItems` (reading the file, and `picture`) and `LearnedPictures`. Done when the learning tests
   pass.
5. **`tools/learn_pictures.py`:** leave the four pictures out. Done when its test passes.
6. **Measure after**, with the same replay, and look at every changed name (criterion 6).

## Documentation Sync

- `docs/items.md` (Item-Pictures): what happens to a picture that scrolls share, and to a wrong name already kept.
- `docs/design.md` (Design-Decision): one sentence in "Learning".
- `docs/release-notes/upcoming/` (User-Visible): a file for this item, under "Fixed".
- `docs/capabilities/reading/learned-items`: the description, once the item is at implement.
- Not fired: README, examples, plugins, displays, recordings, game-data, compatibility (no reader's limits change), CONTRIBUTING,
  AGENTS.

## Verification

The tests and the replay cover every criterion. No recording shows the deed itself, so its tests put its name on the real
Greater and Intermediate pictures kept in `tests/fixtures/tier-icons`.
