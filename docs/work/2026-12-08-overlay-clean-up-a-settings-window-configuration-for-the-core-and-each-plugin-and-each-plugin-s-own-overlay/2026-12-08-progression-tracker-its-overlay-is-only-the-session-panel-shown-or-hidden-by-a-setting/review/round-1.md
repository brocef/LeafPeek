---
verdict: accepted
judges: 1
---

# Review, round 1

Separate read-only reviewer (tcw:reviewer). Checks run then: the three test files 69 passed; full suite 1448 passed,
4 skipped; check-rules exit 0; `tcw validate` clean. No product code changed for this item: the only changes under
leafpeek/ in the tree (`shape_message` in plugin.py, `_shape` in host/plugins.py) are the deal labels item's.

Criteria:

1. Met: `test_its_only_settings_are_started_and_shown` (no `settings` in plugin.yaml; the file holds exactly `started`
   and `shown`).
2. Met: `test_a_hidden_plugin_still_gets_states_and_clicks`. While hidden, states and the click still arrive and the
   view keeps the panel, data and text. The overlay drops the row, the button, the text and the handle. Shown again,
   the row drawn while hidden is back.
3. Met: `test_the_tracker_keeps_counting_and_saving_on_the_host_s_messages` (saves at 1000 and 1013, the ended session
   in sessions.jsonl, all 7 drawings with no shapes and a panel).
4. Met: docs/plugins.md:10 and the capability description.
5. Met (checks above).
6. Not checkable here: the owner's hand check, in the QA plan.

The new tests fail against broken behaviour. The reviewer broke four behaviours with pytest add-ons, changing no
repository file, and each test failed:
- the host dropping clicks;
- the overlay ignoring `shown`;
- a hidden plugin's handle still drawn (`assert 2 == 1`);
- the kit never drawing on a state.

The two numbers the round corrected in the plan are right. The first save is at 1000, because the kit draws again
after the click while `_saved_at` is 0. There are 7 drawings: five states and two clicks.

`declared(name)` in tests/test_host_settings.py reads each setting's default from the plugin's own plugin.yaml, the
same field the host uses (settings.py:148-151, :258). So it still fails if the host writes a different default, or
drops or adds a setting. It cannot catch a wrong default written in plugin.yaml itself. For the Debugger that is pinned
by tests/test_debugger.py:278; for the Market Analyzer it is the deal labels item's to pin. This is accepted. Replacing
the Debugger-only mapping was asked for by the orchestrator, and it fixed a check the deal labels item had broken.

Belongs to this change: nothing that blocks. The host test waits on real time (15-second limit), as the plan's Risks
say.

Needs a separate change: none.
