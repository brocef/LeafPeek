# Plan

1. **Tests first:** `tests/test_named_by_the_hand.py`, with a recorded description pasted where the game puts it, the hand drawn, and both readers run. Proof: the cases with a name fail before the change.
2. **The rule:** `leafpeek/engine/learning.py`, `Learner.complete` and `_under_mouse`, with two small functions beside them. Proof: the new tests and the near ones pass.
3. **Each condition broken on purpose:** a test must fail for each.
4. **The sweep,** 231 places in each case, with 0.2.0's code, main's and the new one (criteria 1 and 2); the recorded pictures on main and now (criterion 4); the time for a picture (criterion 5).

## Documentation Sync

- `docs/items.md` [Item-Pictures]: the rule, under "Pictures that several items share".
- `docs/design.md` [Design-Decision]: one line where the hand's two places are described (section 6.5).
- `docs/release-notes/upcoming/` [User-Visible]: a file for this item.
- `docs/capabilities/reading/learned-items/description.md`: when the item under the mouse has a name.
- `docs/compatibility.md`: no row names this; no change.

## Verification

The whole suite and Windows are left to whoever merges.
