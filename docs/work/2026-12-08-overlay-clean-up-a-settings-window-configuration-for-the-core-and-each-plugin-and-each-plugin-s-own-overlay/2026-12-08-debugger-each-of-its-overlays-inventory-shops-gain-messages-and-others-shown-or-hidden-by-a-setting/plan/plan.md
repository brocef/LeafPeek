# Plan: the Debugger's drawings, each shown or hidden by a setting

Follows the spec beside this folder (`spec/spec.md`, with its Decision and "Changes after spec review 1"). Criterion
numbers below are the spec's acceptance criteria.

## Before starting

- **This starts only after the configuration part has landed** (it is this item's blocker:
  `…/2026-12-08-configuration-for-the-core-and-each-plugin-files-made-with-their-defaults-at-start-per-user-on-a-hosted`).
  This plan uses what that part brings, by the names its plan gives them:
  - a `settings:` block in `plugin.yaml`, each setting with `type`, `default` and `description` (its step 2);
  - `plugin.settings`, a read-only mapping in `leafpeek/plugin.py`, filled from `hello` before `on_start` runs and
    replaced when a `{"type": "settings", "settings": {...}}` message arrives (its step 5); it is empty when `hello`
    had none;
  - `settings/plugins/<name>.yaml`, written by the host at construction with `started`, `shown` and the plugin's own
    settings (its step 6), under `<folder>/settings` when `Host` is given no `settings_folder`;
  - the `setting` message, `{"type": "setting", "owner": ..., "name": ..., "value": ...}`, accepted by `Host.send`
    (its step 7);
  - the view's `settings` and each plugin's `shown`, and the overlay's `Screen` reading them (its step 8).
  Before step 1, check these names in the landed code (`leafpeek/plugin.py`, `leafpeek/host/host.py`,
  `leafpeek/host/settings.py`). If one differs, use the landed name; the steps do not otherwise change.
- **Work going on elsewhere.** Another agent may be changing `leafpeek/plugins/market_analyzer/` and
  `leafpeek/builtin/player_shop.py`. This plan changes neither; do not commit them with this item's work.
- After every step: `.venv/bin/pytest` passes, and `.venv/bin/leafpeek check-rules leafpeek/` exits 0.

## Decisions this plan makes (the spec left them open)

1. **Where each area belongs.** `leafpeek/plugins/debugger/main.py` gains:
   - `SETTINGS`, the seven names in the spec's order;
   - `AREA_SETTINGS = {"inventory": "show_inventory", "shop": "show_shops", "player_shop": "show_player_shops",
     "descriptions": "show_descriptions", "gain_lines": "show_gain_messages"}`;
   - `setting_for(name)`, which gives `AREA_SETTINGS.get(name, "show_read_areas")`: every other area, those of
     LeafPeek's status bar and minimap and those of a player's own readers, falls under `show_read_areas`;
   - `chosen(settings)`, the set of the seven that are on: a name missing from `settings` counts as on, so that an
     older host, and tests that never send `hello`, draw everything as today.
2. **`items()` and `boxes()` take `shown`**, a set of setting names, as a keyword argument defaulting to all seven,
   so the existing tests call them unchanged (spec, "How the Debugger follows them").
3. **The drawing function** becomes a named function, `draw(state)`, that works out `chosen(plugin.settings)` once and
   gives `[*boxes(state, shown=...), *(noticed(...) if "show_recent_events" is on), *items(state, shown=...)]`, in
   today's order. The event functions keep appending to `last` whatever the settings say (goal 4).
4. **"Same as before" is checked against a file made from today's code.** Step 1, before `main.py` changes, writes
   the whole drawing of a made state into `tests/fixtures/debugger/all-on.json`; criterion 2's test compares with it
   from then on. That file holds only made values (no recording, nothing from the game), so it may be committed.
5. **"Exactly its own and nothing else" (criterion 3) is tested by taking the drawing apart.** For each setting, the
   drawing with only that setting on is its own part. The test checks that the seven parts, put together, are exactly
   the all-on drawing (none missing, none shared); that turning one setting off gives the all-on drawing with exactly
   that part taken out, in the same order; and that each part holds what the spec's table gives it (named in step 3).
   This way the test does not repeat the drawing code to work out what to expect.
6. **Criterion 8 through a host uses `show_read_areas`, not `show_inventory`.** A test host gets its state only from
   pictures the engine reads, and the only ready-made picture is the status bar's (`frame_with("level-41")` in
   `tests/test_status_bar.py`, from which the Debugger already draws "244913 75.53%" in
   `tests/test_host.py:120`). Making a picture of an open inventory for a host test would be a large piece of work
   for the same proof. What criterion 8 checks (a `setting` message reaches the running Debugger and its next drawing
   follows, with no restart) does not depend on which setting it is. That `show_inventory: false` removes the
   inventory's outlines and rows is checked on made states (criterion 3) and by hand (QA, step 2 of the QA plan).
   **The orchestrator should confirm this narrowing.**

## Steps

### 1. Made states and today's drawing, before anything changes

- `tests/test_debugger.py`:
  - a fixture `fresh` (used by every test that touches the module's `plugin` or `last`): `last.clear()` and
    `plugin.receive({"type": "settings", "settings": {}})` before and after the test, so no test leaves settings or
    events behind for another.
  - `everything()`, a made `State` holding: an `inventory` (one named slot, one unknown, one empty), a `shop` (one item
    and one unreadable row), a `player_shop` (one row and one unreadable row), `descriptions` (one equipment item and
    one worn item), `gain_lines` read with two lines (one with an item), `hp_text` read, `mp_text` not read (reason
    `"covered"`), with values and areas made as the existing tests make them (reuse the values of
    `test_items_are_outlined_and_described` and `test_a_player_shop_says_which_part_of_its_list_is_shown`).
  - `unread()`, a made `State` whose `inventory`, `shop`, `player_shop`, `descriptions` and `gain_lines` areas all
    have a reason, plus `hp_text` read.
  - a helper `drawn(state, **off)` that sends `plugin.receive({"type": "settings", "settings": {**{s: True for s in
    the seven}, **off}})` and returns `json.loads(json.dumps(plugin.drawing(state)))`. (In this step it is called
    with no `off`; the names are written out in the test until step 2 adds `SETTINGS`.)
  - `tests/fixtures/debugger/all-on.json` (new): `drawn(everything())`, with one `level_up` event received through
    `plugin.receive` first, written once by running the helper against today's `main.py` (a few lines in the
    scratchpad, not a test). Look at the file before keeping it: it must hold the inventory's, shop's, player shop's
    and descriptions' outlines and rows, the gain-line texts, the HP and MP boxes, and the event row.
  - `test_with_everything_on_the_drawing_is_as_before` (criterion 2): `drawn(everything())`, with the same event,
    equals the file.
- Done when: the new test passes against unchanged `main.py`, and every existing test in `tests/test_debugger.py`
  still passes unchanged.

### 2. The seven settings declared

- `leafpeek/plugins/debugger/plugin.yaml`: a `settings:` block with `show_inventory`, `show_shops`,
  `show_player_shops`, `show_descriptions`, `show_gain_messages`, `show_read_areas`, `show_recent_events`, in that
  order, each `type: boolean`, `default: true`, and the description given in the spec's settings table, word for
  word.
- `leafpeek/plugins/debugger/main.py`: `SETTINGS` (decision 1); nothing reads it yet.
- `tests/test_debugger.py`:
  - `test_the_settings_are_declared` (criterion 1, first half): `yaml.safe_load` of `plugin.yaml` gives a `settings`
    mapping whose names, in order, are `SETTINGS`; each is `{"type": "boolean", "default": True, "description": ...}`
    with a description of one line under 200 letters.
  - `test_the_settings_file_is_made_with_them_all_on` (criterion 1, second half): `leafpeek.Host(PushInput(),
    tmp_path)` made (not started) with an empty folder; `yaml.safe_load` of `tmp_path/settings/plugins/debugger.yaml`
    has the keys `started`, `shown`, then `SETTINGS`, in that order, all `True`. (A declaration the configuration
    part refused would be missing from the file, so this also proves the block is valid.)
  - the `drawn` helper now uses `SETTINGS`.
- Done when: those tests pass; the drawing is unchanged (step 1's test still passes).

### 3. The Debugger follows its settings

- `leafpeek/plugins/debugger/main.py`: `AREA_SETTINGS`, `setting_for`, `chosen` (decision 1); `items(state, *,
  shown=frozenset(SETTINGS))` leaves out an item whose `AREA_SETTINGS[name]` is not in `shown`; `boxes(state, *,
  shown=frozenset(SETTINGS))` keeps today's two skips (`name in ITEMS and not area.reason`, `name in SAME_PLACE`) and
  adds one more: `setting_for(name) not in shown`. This one line is what puts an item area that was not read under
  its item's setting, and the unread `gain_lines` box under `show_gain_messages`. `draw(state)` (decision 3) replaces
  the lambda at `main.py:156`. The module's opening line says each kind of drawing has a setting. No change to what
  is drawn when a setting is on.
- `tests/test_debugger.py` (all with `fresh`):
  - `test_each_setting_hides_only_its_own` (criterion 3, decision 5), parametrized over `SETTINGS`, on
    `everything()` with one event: the seven "only this one on" drawings, their shapes and rows put together, are the
    all-on drawing's, each shape and row in exactly one of them; the drawing with that one off is the all-on drawing
    less exactly its own part, order kept. Each part holds what the spec's table says: `show_inventory` the row
    starting `inventory:` and the slot outlines; `show_shops` the row starting `shop:`; `show_player_shops` the row
    starting `player shop:`; `show_descriptions` the row starting `under the mouse:`; `show_gain_messages` the box
    around `gain_lines` and the two texts beside its lines; `show_read_areas` the HP box and label and the MP red box
    and `covered`; `show_recent_events` the event row and nothing on the game.
  - `test_an_unread_gain_area_follows_its_setting` (criterion 3, second state): on `unread()`, with
    `show_gain_messages: false` the red box at the `gain_lines` area and its reason are gone and nothing else is; with
    any other single setting off they are still there.
  - `test_an_item_area_that_was_not_read_follows_its_item_s_setting` (criterion 4), parametrized over the five pairs
    of `AREA_SETTINGS`: on `unread()`, that setting off draws no box and no text at that area; `show_read_areas: false`
    with that setting on still draws its red box and reason.
  - `test_a_player_s_own_reader_is_one_of_the_read_areas` (criterion 5): an area `my_reader` (read, no label) is
    drawn as a box with `show_read_areas` on, and not at all with it off.
  - `test_everything_the_core_reads_is_shown` (`tests/test_debugger.py:76`, criterion 6) extended: the reader names of
    `BUILT_IN_EXTENSIONS` are still `{*LABELS, *ITEMS, *SAME_PLACE, "gain_lines"}`; `LABELS`, `AREA_SETTINGS` and
    `SAME_PLACE` share no name; every name outside `SAME_PLACE` has `setting_for(name)` in `SETTINGS`; the names that
    fall under `show_read_areas` are exactly those of `LABELS`, so a new reader that comes with LeafPeek fails the
    test until it is given a label or a place in `AREA_SETTINGS`; and every one of `SETTINGS` covers something
    (`AREA_SETTINGS`' values with `show_read_areas` and `show_recent_events` are all seven).
  - `test_events_are_kept_while_their_list_is_hidden` (criterion 7): with `show_recent_events: false`, three events
    through `plugin.receive`; the drawing's panel has no event row; after a `settings` message with it `true`, the
    next drawing lists those three.
- Done when: those tests pass, and step 1's test (criterion 2) still passes against the file it made, with no change
  to the file.

### 4. Through a host: a change applies at once, and all off

Tests only; no code is expected to change. If one fails, the fault is in the configuration part's delivery of
settings, and goes back to that item rather than being worked around here.

- `tests/test_debugger.py`, in the style of `test_a_host_without_an_overlay_or_a_game` (`tests/test_host.py:107`):
  a `leafpeek.Host(PushInput(), tmp_path)` started and fed the PNG of `frame_with("level-41")` until the Debugger's
  shapes hold the text `"244913 75.53%"`.
  - `test_a_setting_applies_without_a_restart` (criterion 8, decision 6): note the Debugger's process id
    (`host._by_name["debugger"]._process._program.pid`, the names in `leafpeek/host/plugins.py` today); send
    `{"type": "setting", "owner": "debugger", "name": "show_read_areas", "value": False}`; within 3 seconds the
    Debugger's shapes hold no `"244913 75.53%"` and no box; the process id is the same, and `debugger.yaml` now holds
    `show_read_areas: false`.
  - `test_with_everything_off_the_debugger_draws_nothing_and_keeps_running` (criterion 9): send all seven as `false`;
    within 3 seconds the Debugger's entry in `host.view()["plugins"]` has no shapes and an empty panel and is still
    `on`; the overlay's shapes for that view (the `Display` helper of `tests/test_host.py`, given the view's plugins)
    hold one drag handle fewer than before and no shape the Debugger drew. Then `show_read_areas` back to `true`:
    within 3 seconds `"244913 75.53%"` is drawn again, with the same process id, which shows it kept getting states.
- Done when: those tests pass. They wait for real time; allow the same slack as `tests/test_host.py`'s `until`
  (15 seconds), so a busy machine does not fail them.

### 5. Documents and records (one block, at the end)

The project declares no Documentation Sync entries (`tcw work docs` says none, and neither `AGENTS.md` nor
`CLAUDE.md` has the section). The documents below are those the spec's criterion 10 names.

- `docs/plugins.md`: the Debugger's row in the table of plugins (line 9) says each of its drawings can be hidden;
  below the table, or in the section the configuration part wrote about settings, a short list of the seven settings
  with what each hides (the spec's settings table, in words).
- `docs/design.md`: the sentence "The Debugger shows every value; a test fails when a new reader is not added to it"
  (line 606 today) becomes "The Debugger shows every value, each kind under one of its settings; a test fails when a
  new reader is not added to it, under one of them".
- `docs/capabilities/tools/overlay/description.md`: after the sentence about the Debugger's outlines and panel, add
  that each kind of thing it draws (inventory, NPC shops, player shops, item descriptions, gain messages, the other
  read areas, the list of recent events) can be hidden with a setting of its own, at once and without restarting.
  No change to its status or gaps.
- `tcw validate` passes.

## Verification (what the tests cannot check)

- The QA plan comment (20261208T204728Z) on the owner's Mac with the game open: each of the seven settings changed in
  `~/LeafPeekData/settings/plugins/debugger.yaml` takes away and gives back its own drawings within about 3 seconds,
  everything else on the overlay staying visible; with all seven off the Debugger has no panel and its button still
  says it is on.
- That the inventory's outlines go when `show_inventory` changes through a running host (decision 6): by hand, in
  step 2 of the QA plan.
- The web page with `--page` follows the same settings, since it shows what the Debugger draws; no test of its own
  (spec, Design).

## Self-review against the spec

Every criterion has a step: 1 (step 2), 2 (steps 1 and 3), 3 (3), 4 (3), 5 (3), 6 (3), 7 (3), 8 (4; narrowed by
decision 6), 9 (4), 10 (5), 11 (every step), 12 (Verification). Every step traces back to one of them. Goal 4 (events
kept while hidden) is criterion 7. The Non-goals stay out: nothing moves to another plugin, no list of single areas,
the default `on` of the Debugger is not changed (spec, Decision 1).

## Risks

- **Step 3 is the only change to how the Debugger draws**, and it comes after step 1 fixed today's drawing in a file,
  so a change to the all-on drawing shows at once.
- **The module's `plugin` and `last` are shared by every test in the file**; the `fresh` fixture puts settings and
  events back after each test, or one test's settings would leak into the next.
- **Host tests wait for real time** (step 4); they use the same `until` slack as `tests/test_host.py`.
