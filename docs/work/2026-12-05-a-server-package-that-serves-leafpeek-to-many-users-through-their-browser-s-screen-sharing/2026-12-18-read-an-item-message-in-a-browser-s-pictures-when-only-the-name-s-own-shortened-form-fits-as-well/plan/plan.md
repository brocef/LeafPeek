# Plan: read an item message when every name that fits stands for one item

## Steps

1. **Measure before.** Record what today's code reads, and which forms fit: all forms of all names, whole names on four grounds, and
   every recorded browser picture on the Mac. The results stay in the scratch folder; the numbers go in the spec and the round.
2. **Tests first**, in `tests/test_gain_messages.py`, seen failing:
   - the 5 names read whole on dark, grey and pale sky ground (criterion 1);
   - a shortened line that only one item can be, read as the whole name;
   - the 3 names that can also be another item, unread (criterion 2);
   - a hidden beginning before a name with two forms that fit (criterion 6), and the same picture read without the longer name;
   - every form that drops one to three letters of its name, never read as another item (criterion 3).

   The made table of these tests goes through the table's index, so that `items.identify` sees it too.
3. **The change**, in `leafpeek/builtin/gain_messages.py`: a function that picks the one drawing from those that fit (D1, D2, D4), and
   the hidden-beginning check over all of them (D3). Done when the tests of step 2 pass.
4. **Measure after**, with the scripts of step 1, and compare line by line (criteria 3, 4 and 5).
5. **Records**, after the item is at implement: `docs/capabilities/helpers/gain-messages/tcw-capability.yaml`.

## Documentation Sync

- `docs/design.md` section 8.4 [Design-Decision]: the rule for the name.
- `docs/compatibility.md` [Compatibility]: the Windows row says "exactly one known name fits"; it becomes one known item.
- `docs/release-notes/upcoming/<item folder>.md` [User-Visible]: under "Fixed".
- No other entry fires: no command, setting, plugin interface, table or picture rule changes.

## Verification

- The gain message tests, `check-rules leafpeek/` and `tcw validate`. The orchestrator runs the whole suite.
- Not checkable here: a real picture of one of the 5 names (none was recorded), and the owner's 240 pictures, which are on the
  Windows PC.
