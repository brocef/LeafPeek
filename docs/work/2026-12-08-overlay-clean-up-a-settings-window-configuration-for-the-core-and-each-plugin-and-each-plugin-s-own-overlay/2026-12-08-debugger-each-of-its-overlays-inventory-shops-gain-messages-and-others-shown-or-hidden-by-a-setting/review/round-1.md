---
verdict: accepted
judges: 1
---

# Review, round 1

Separate read-only reviewer (tcw:reviewer). Checks run then: `tests/test_debugger.py`, `tests/test_host_settings.py`,
`tests/test_status_bar.py` 192 passed; full suite 1380 passed, 4 skipped, 1 failed. The failure was
`tests/test_plugins.py::test_a_loud_plugin_does_not_hold_up_the_host_and_its_log_keeps_its_size`, a new test in the logs
item's unfinished work. It failed its 0.1-second timing check and passed alone, and it never touches the Debugger. It
has been passed to the logs item. check-rules exit 0; `tcw validate` clean.

The fixture is not circular: the reviewer drew `everything()` with HEAD's main.py loaded on its own and got exactly
`tests/fixtures/debugger/all-on.json` (17 shapes, 15 panel rows). The new code draws the same with all seven settings
on, and with an empty settings message (a missing setting counts as on, `chosen()` uses `.get(name, True)`).

Criteria:

1. Met: `test_the_settings_are_declared`, `test_the_settings_file_is_made_with_them_all_on`.
2. Met: `test_with_everything_on_the_drawing_is_as_before`, against the fixture checked as above.
3. Met: `test_each_setting_hides_only_its_own` (every shape and row belongs to exactly one setting);
   `test_an_unread_gain_area_follows_its_setting`.
4. Met: `test_an_item_area_that_was_not_read_follows_its_item_s_setting`.
5. Met: `test_a_player_s_own_reader_is_one_of_the_read_areas`.
6. Met: `test_everything_the_core_reads_is_shown`, extended.
7. Met: `test_events_are_kept_while_their_list_is_hidden` (main.py:173-175).
8. Met in narrowed form: `test_a_setting_applies_without_a_restart` uses `show_read_areas` instead of
   `show_inventory`. The orchestrator confirms the narrowing asked for by plan decision 6. A host test with an open
   inventory needs a made inventory picture, a large piece of work for no extra assurance. `show_inventory` hiding the
   inventory is covered on made states (criterion 3) and in QA step 2.
9. Met: `test_with_everything_off_the_debugger_draws_nothing_and_keeps_running` (same process id before and after).
10. Partly met at review. The tools/overlay capability record is done and accurate ("within about 3 seconds"). The
    edits to docs/plugins.md (the Debugger's row at :9 and a paragraph near :95) and docs/design.md (:607) are held back
    because the logs item is changing those files at the same time. Their proposed text, in implement round 1, is
    right, with one wording fix: the unread-area sentence should read "…goes with its own setting (the gain lines' with
    `show_gain_messages`)". The item is not committed until these are applied after the logs item is committed.
11. Met for this item (above).
12. Not checkable here: the owner's check by hand, in the QA plan.

The four departures in implement round 1 are all justified:
- the tests/test_host_settings.py changes (the `DEBUGGER` mapping is read from plugin.yaml);
- the quoted descriptions;
- criterion 8's box check, which allows the gain-lines box;
- "about 3 seconds" in the record.

Belongs to this change: the document edits and the wording fix in criterion 10, which must be applied before this item
is committed.

Needs a separate change: the logs item's loud-plugin timing test (passed to that item's implement).

## After the review (orchestrator, 2026-12-09)

The held-back document edits were applied after the logs item's commit (a282a75), with criterion 10's wording fix:
the Debugger's row in docs/plugins.md, a paragraph on its seven settings in docs/plugins.md, and the sentence in
docs/design.md. Criterion 10 is now met.
