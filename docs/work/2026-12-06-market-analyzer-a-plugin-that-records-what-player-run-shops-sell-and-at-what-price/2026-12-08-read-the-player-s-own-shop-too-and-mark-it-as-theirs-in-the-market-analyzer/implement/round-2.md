# Implement round 2

Answers review round 1 (`review/round-1.md`, verdict rejected), its three findings under "Belongs to this change". Round
1's work is still uncommitted in the tree and is kept; this round adds to it. `leafpeek/builtin/player_shop.py` and
`tests/test_player_shop.py` were not touched (another item is changing them).

## What was done, by step (plan steps 9 to 12, added this round)

9. **The folded name** (review finding 1). `leafpeek/builtin/status_bar.py`: a new reader `FoldedName`
   (`name_folded_text`, on the name's area) produces `character_name_folded`, the name read with the names' letters less
   the capital I, so every I is read as l and the reading is unique when the only doubt was I or l. Declared
   `ValueDefinition("character_name_folded", announced=False)`: plugins get it, no events are made. `character_name` and
   its reader are unchanged, so sessions and the identity check behave as before. It is a separate reader because one
   reader's values are accepted together (`_Unit.complete` in `leafpeek/engine/state.py`), and the folded name must be
   accepted while `character_name` is not read.
   Tests in `tests/test_status_bar.py`: "Maple", "Ivy" and "IlIa" give `character_name` None ("ambiguous") and the folded
   name "Maple", "lvy", "llla"; "Snow" gives "Snow" for both; a covered name gives neither; unread names give both equal.
   The committed pictures' expected readings gained `character_name_folded: None` (their name is painted over).
   `tests/test_status_bar_recordings.py` checks every reading against the owner's labels, which have no folded name; it now
   works the expected one out from the labelled `character_name`.
10. **Compare with I and l as one letter, using the last name read** (review findings 1 and 3).
    - `visits.own(seller, player)` compares the seller with every I written as l against the folded name.
    - `market_analyzer/main.py`: `_player(state)` gives `character_name_folded` as last accepted, visible or not; `step`
      puts it in the visit's context, and `rows` works the mark out from the seller shown and `_player` (the branch that
      took the open visit's mark is gone; the two now give the same answer by construction).
    - `debugger/main.py`: `items` passes the last `character_name_folded` to `player_shop`, which folds the seller the
      same way. The new reader shares the name's area, so `SAME_PLACE` keeps the Debugger from outlining and labelling
      that area twice; `test_everything_the_core_reads_is_shown` counts it.
    - Decision on finding 3: both use the last name read. The name changes only with the character, and the core forgets
      every value when a new session starts, which a change of character causes (`state.py`, `_replace` calls `_start`,
      which calls `unit.forget()`), so the last name read is always the current character's. Taking only the visible name
      would make the cue blink off whenever something covers the status bar while the shop is open, and would disagree
      with the stored mark, which keeps the name for the whole visit (spec goal 2).
    - Tests: `test_a_name_with_a_capital_i_or_a_lowercase_l_is_marked_too` (a made-up seller with capital I's is marked 1
      against the folded name, another seller 0, the row says "Your shop" in `OWN`);
      `test_the_last_known_name_marks_the_shop_while_the_status_bar_is_hidden`; the Debugger test gained the folded
      seller and the hidden status bar cases; `test_the_values_are_printed_above_their_places` checks the shared area is
      not drawn again. `Game.state` in the Market Analyzer tests now gives `character_name_folded`, with `bar_shown`.
11. **A safe upgrade** (review finding 2). `store.py`: `_columns(db, table)`; when `alter table ... add column` fails with
    "duplicate column name", another program opening the same database added it first, and that is taken as done; any
    other error is raised. Test `test_two_programs_upgrading_one_older_database_at_once_both_open_it` makes this program
    see the old columns after another has added `own`; the store opens and the column is there once.
    Also tried for real (scratchpad script, not in the repository): four processes opening one older database at the same
    moment, 30 times; all 120 opened, with and without the fix, so the race was not reproduced outside the test (the gap
    between looking and adding is very short). The test is the evidence that it is handled.
12. **Records**, below.

Red first: the new and changed tests were written before the code and run: 62 failed (the status bar tests on the
missing value, the Market Analyzer and Debugger tests on the missing `character_name_folded` handling and `_columns`).
Two tests whose first red was not their own assertion (the Debugger's shared-area test failed at import, the upgrade test
on the missing `_columns`) were checked again by breaking each fix after it was made: without `SAME_PLACE` the label test
fails on the extra label; without the "duplicate column name" check the upgrade test fails with
`sqlite3.OperationalError: duplicate column name: own`. Both files were restored after.

On the owner's own-shop recording `m0-p2-1366-sharp-2026-12-03` frame 1 (scratchpad script, printing only yes or no, no
names): `character_name` and `character_name_folded` are both read and equal, and `own(seller, folded name)` is True. A
whole status bar read of a name of twelve alternating I's and l's takes 2 to 6 ms with the extra reader.

## Test results (run just now)

- `.venv/bin/pytest -q`: 1157 passed, 4 skipped in 246.05s, exit 0. (The first full run, before the recordings test
  was given the folded name, failed one test there: `test_nothing_is_read_wrongly_when_part_of_the_status_bar_is_covered`,
  KeyError on `character_name_folded`; fixed as in step 9.)
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## Records changed

- `docs/capabilities/reading/status-bar` (description and gap): the folded name is offered; names with I or l are still not
  read as `character_name`. Added to the item's `capabilities.yaml` as changed.
- `docs/capabilities/plugins/market-analyzer` gap: the mark compares with I and l as one letter, so another character
  whose name differs only by those letters would be marked as the player's own (replaces "marked as another's").
- `docs/design.md` section on the built-in readers: the status bar's `character_name_folded`.
- The spec: Capability changes (status bar), Problem 3, Goal 2, Goal 6, Design (status bar, Market Analyzer, which name
  while hidden, Overlay, Debugger, store upgrade), criteria 3, 5, 7 and a new 10, Risks.
- The plan: steps 9 to 12.
- The QA plan comment (2026-12-08T18:39:40Z): its environment now says the name must have been seen once since LeafPeek
  started, and its closing note no longer says names with I or l show as another's.
- Documentation sync: `CLAUDE.md` has no Documentation Sync entries; `docs/design.md` was updated as above. README and
  `docs/plugins.md` do not list the status bar's values.

## What the plan or spec got wrong

- The spec's Risks said a name with a capital I or a lowercase l would be marked as another's shop; in fact
  `character_name` is never read for such a name, so the mark was always unknown and the cue never showed (review
  round 1). The spec now says what the code does.
- Plan steps 2, 4 and 5 used `character_name`, visible only, in the plugin and the Debugger; the overlay's branch on the
  open visit then gave a different answer from the Debugger while the status bar was hidden. Both now use the last
  `character_name_folded`; the spec's Design gives the reason.
- The plan did not foresee that a new status bar value must be added to the recordings test's expected labels, nor that
  the Debugger requires every reader to be shown or named (`test_everything_the_core_reads_is_shown`).
- The upgrade assumed one program opens the database at a time.

## Rejections answered

- `review/round-1.md`, findings 1, 2 and 3 under "Belongs to this change": steps 9 and 10, 11, and 10. The findings
  listed there as needing a separate change were not worked on here.
