# Implement round 1

First round; it answers no rejection.

## Names taken from the configuration item

Checked against the committed code (c52861a) before step 1. All match the plan: `plugin.settings` (a read-only
mapping, filled from `hello` and replaced by a `{"type": "settings", "settings": {...}}` message,
`leafpeek/plugin.py:92`, `:152`, `:166`); `Host(frames, folder, ..., settings_folder=None)` writing
`<folder>/settings/plugins/<name>.yaml` (`leafpeek/host/host.py:36-43`, `:68`); the `setting` message checked by
`Host.send` (`host.py:131-155`); `host._by_name[...]._process._program.pid` (`host.py:52`,
`leafpeek/host/plugins.py:169`, `:270`). The Debugger reads every setting with `settings.get(name, True)` (in
`chosen`), so a missing one counts as on.

## Steps

1. **Made states and today's drawing.** `tests/test_debugger.py` gained the `fresh` fixture, `everything()`,
   `unread()`, `drawn(state, **off)`, `level_up()` and `test_with_everything_on_the_drawing_is_as_before`.
   `tests/fixtures/debugger/all-on.json` (new) was written once from the unchanged `main.py` by a scratchpad script;
   it was read before keeping it: it holds the inventory's two outlines and rows, the shop's and player shop's outline
   and rows, the descriptions' two outlines and rows, the gain-line box and its two texts, the HP box and `13/20`, the
   MP red box and `covered`, and the event row. It holds only made values. The test passed against unchanged code, and
   went red when the order of the drawing was changed on purpose.
2. **The seven settings declared.** `leafpeek/plugins/debugger/plugin.yaml` has the `settings:` block, in the spec's
   order, each `type: boolean`, `default: true`, with the spec's descriptions word for word (quoted; see below).
   `SETTINGS` is in `main.py`. `tests/test_host_settings.py` (handed to this item by the orchestrator; not in the
   plan) had two checks that the Debugger's file holds only `started` and `shown`; they now also expect the Debugger's
   own settings, all true: a new `DEBUGGER` mapping at lines 19-20, read from the Debugger's `plugin.yaml` so it cannot
   drift from it; the `BUNDLED` loop in `test_files_are_made_with_the_defaults` (line 86); and
   `test_a_missing_setting_is_added_and_started_false_is_kept` (line 124, `started` false, `shown` true and every
   declared setting true). The check of the core's settings in that file (lines 83-84, 94-95) is the logs item's and
   was not touched. Tests: `test_the_settings_are_declared` and
   `test_the_settings_file_is_made_with_them_all_on` (a `Host` made, not started, in `tmp_path`, with `LEAFPEEK_DATA`
   pointed into `tmp_path`). `drawn` uses `SETTINGS`.
3. **The Debugger follows its settings.** `main.py`: `AREA_SETTINGS`, `setting_for`, `chosen`; `items()` and `boxes()`
   take `shown` (a keyword argument, all seven by default), `boxes()` skips an area whose `setting_for(name)` is off;
   the lambda became `draw(state)`, which reads `plugin.settings` at each drawing and leaves out `noticed()` when
   `show_recent_events` is off, while the event functions keep appending to `last`. Module docstring updated. Tests,
   all with `fresh`: `test_each_setting_hides_only_its_own` (seven cases), `test_an_unread_gain_area_follows_its_setting`,
   `test_an_item_area_that_was_not_read_follows_its_item_s_setting` (five cases),
   `test_a_player_s_own_reader_is_one_of_the_read_areas`, `test_events_are_kept_while_their_list_is_hidden`, and
   `test_everything_the_core_reads_is_shown` extended as the plan says. These were written first and seen to fail
   (15 failures with only the names added to `main.py`); after the change they pass, and step 1's test still passes
   against the unchanged fixture. Turning the new skip in `boxes()` off on purpose made 14 of them fail again.
4. **Through a host.** A `host` fixture starts a `Host` in `tmp_path` and feeds `frame_with("level-41")` until the
   Debugger draws `244913 75.53%`. `test_a_setting_applies_without_a_restart` (criterion 8, with `show_read_areas`, as
   decision 6 says) and `test_with_everything_off_the_debugger_draws_nothing_and_keeps_running` (criterion 9: no shapes
   and an empty panel, still `on`, one handle fewer in the overlay's shapes made by `test_host.Display`, no Debugger
   text on the overlay, then `show_read_areas` back on draws the EXP again with the same process id). Both went red
   when `draw` was made to ignore the settings on purpose. No code changed in this step.
5. **Documents and records.** `docs/capabilities/tools/overlay/description.md` says each kind of thing the Debugger
   draws can be hidden by its own setting. `docs/plugins.md` and `docs/design.md` are on the logs item's list of files,
   so, as the orchestrator asked, they were not edited; the exact edits are below. `tcw validate` passes.

## What the plan or spec got wrong

- **Two lines in `tests/test_host_settings.py` pinned the Debugger's settings file to `started` and `shown` only**
  (`test_files_are_made_with_the_defaults`, through `BUNDLED`, and
  `test_a_missing_setting_is_added_and_started_false_is_kept`). The plan did not name that file; declaring the seven
  settings made both wrong. The orchestrator gave the file to this item, and both were changed in step 2.
- **The descriptions must be quoted in `plugin.yaml`.** Written bare in YAML's one-line `{...}` form, a description
  with a comma ("…reads, with its value…") is cut at the comma, and the host left the setting out with a line in the
  log. `test_the_settings_are_declared` caught it. Every description is now in double quotes; the words are the
  spec's.
- **Criterion 8's "no box" was too strong.** The status-bar picture used by the host test also gives a `gain_lines`
  area, whose box belongs to `show_gain_messages` and rightly stays when `show_read_areas` is off. The test now checks
  that every box left is at an area of another setting, and first checks that the status bar's boxes were there before
  the change, so the check is not empty.
- **Order of work.** Step 3 was done before step 2, while the question above about the logs item's test file was
  open; step 3 needs no `plugin.yaml`. The result is the same as in the plan's order.
- **The capability record says "within about 3 seconds"**, not "at once" as the spec's capability line does: a
  change in the file is taken in after about 3 seconds (the configuration item), and the record already says so for
  the core's settings. A change from a display applies at the next drawing.

## Records changed

- `docs/capabilities/tools/overlay/description.md` (`leafpeek.capabilities/tools/overlay`, as `capabilities.yaml`
  declares). Status and gaps unchanged. No taxonomy change.

## Document edits waiting for the logs item

### `docs/plugins.md`, the Debugger's row (line 9)

Old:

```
| Debugger | everything that is read and where, with each item outlined and described, and what was noticed last |
```

New:

```
| Debugger | everything that is read and where, with each item outlined and described, and what was noticed last; each kind of drawing can be hidden with a setting of its own (below) |
```

And after the paragraph that starts `**Reading.**` in the section `## Settings`, a new paragraph:

```
**The Debugger's settings**, in `settings/plugins/debugger.yaml`, are all `true` at first; each hides one kind of its
drawing and nothing else: `show_inventory` (the inventory's outlines and rows), `show_shops` (an NPC shop's),
`show_player_shops` (a player shop's), `show_descriptions` (the item description under the mouse), `show_gain_messages`
(what was read beside each gain message), `show_read_areas` (the box and value of every other area read, the status
bar's, the minimap's and those of a player's own readers) and `show_recent_events` (the list of the last things
noticed; it is still kept while hidden). An item area that was not read, with its red box and reason, goes with its
item's setting. With all seven off the Debugger draws nothing but keeps running.
```

### `docs/design.md`, line 607

Old:

```
The Debugger shows every value; a test fails when a new reader is not added to it.
```

New:

```
The Debugger shows every value, each kind under one of its settings; a test fails when a new reader is not added to it, under one of them.
```

### Applied

Applied on 2026-12-09, after the logs item was committed (a282a75), to the files as that commit left them; the logs
item's changes are kept. The Debugger's row and the `docs/design.md` sentence are as above. The new paragraph sits
after the `**Reading.**` paragraph, as above, with the wording fix from review round 1 (criterion 10): an item area
that was not read now "goes with its own setting (the gain lines' with `show_gain_messages`)" in place of "goes with
its item's setting".

## Results (run just now)

- `.venv/bin/pytest -q tests/test_debugger.py`: 36 passed.
- `.venv/bin/pytest -q` (whole suite, foreground, after the logs item's change in progress stopped failing): 1371
  passed, 4 skipped, 0 failed.
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

No Documentation Sync entries are declared in this project (`CLAUDE.md` has no such section), so none were evaluated.
