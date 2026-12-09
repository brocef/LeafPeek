# Implement round 1: settings for the core and each plugin

This is the first implement round, so it answers no earlier rejection. Nothing is committed yet. The work was done in two
sittings. Steps 1-8 were done first and paused, with a handoff written (`handoff-20261208T205714Z.md`). Steps 9-11 were done
after resuming.

## What was done, step by step

1. **The manifest's `on`, and the folder name `core`.** `leafpeek/host/plugins.py`: `Manifest.read` reads `on` whether YAML
   gives the key as `"on"` or as `True`, and refuses a value that is not true or false. `find` skips a folder named `core` and
   logs why (constant `CORE`). New test plugin `tests/plugins/off/`; tests at the end of `tests/test_plugins.py`.
2. **Declarations and values.** New `leafpeek/host/settings.py` (reading a `settings:` block, checking values, writing and
   reading a file's text). New `leafpeek/host/settings.yaml` (the core's settings: `data_folder`, `text_size`,
   `capture_delay`, `record_moments`, `debug_pictures`). `pyproject.toml`'s package data now includes `host/settings.yaml`.
3. **One owner's file.** Class `File` in `leafpeek/host/settings.py` (`open`, `check(now)`, `set`), with a clock and a
   file-replacing function that tests can swap. The tests for steps 2 and 3 are in the new `tests/test_settings.py`. They
   failed at first because the module did not exist. Breaking the two-checks rule on purpose made three of them fail.
4. **The LeafPeek folder and the data folder.** `leafpeek/frames/data.py`: `leafpeek_folder()`, `chosen_data_folder()`, and
   `data_folder()`, which reads `core.yaml` once for each LeafPeek folder. The places that use them now call the right one:
   `leafpeek/tools/overlay.py`, `leafpeek/tools/browser_app.py` (`host_for(data_folder, leafpeek_folder, share)`),
   `leafpeek/tools/run.py`, and `tests/test_browser_share.py`. New tests are in `tests/test_recording.py`.
5. **The plugin kit.** `leafpeek/plugin.py`: `plugin.settings` (read-only), `@plugin.on_settings`, the `settings` message, and
   a setting used in the module's opening example. Test in `tests/test_plugins.py`.
6. and 7. **The host.** `leafpeek/host/host.py`:
   - New keyword-only arguments `settings_folder`, `local` and `first_values`, and a new `core_settings` property.
   - The `setting` message. `turn` writes `started`, and `text_size` writes the `text_size` setting.
   - Each settings file is checked once a second, and a separate settings notice is shown for 10 seconds.

   `leafpeek/host/plugins.py`: `Running` takes a function that gives its settings, starts according to `started`, sends the
   settings in `hello`, and has `configure()`. New test plugins `tests/plugins/settings/`, `wrong_settings/` and
   `broken_command/`. New `tests/test_host_settings.py`; breaking the rule that turning a plugin on always takes effect made its
   test fail. The refused `setting` messages were added to `tests/test_host.py`.
8. **The overlay follows the settings.** `leafpeek/host/screen.py`: the text size and the delay are read from the view's
   `settings`, and the value last sent counts for up to a second (plan decision 6). The buttons send `setting` messages, a
   plugin's button sends `started`, and `shown: false` hides that plugin's shapes and panel rows. New `old_values(file)`.
   `tests/test_host.py`: the `Display` helper and the overlay tests were changed, and five tests were added. Those tests failed
   against the old `screen.py`.
9. **`leafpeek run`: folders, first values, recordings controlled by settings, and the start-up order.**
   - New `leafpeek/host/early.py`. `hold(echo=True)` keeps up to 1,000 records logged to the `leafpeek` logger. With `echo`,
     it also prints each one on standard error at once, in the same form Python uses when nothing else prints them.
     `release(handler)` takes the holding handler off the logger and passes the kept records to `handler`, or drops them when
     `handler` is None. It does nothing when nothing is held.
   - `leafpeek/host/host.py`:
     - `Host.start` calls `self._open_log()`, which returns None in this item (decision 2).
     - When it gets a handler, it writes "LeafPeek started" and then the line from `Host.where(settings, data)` (for example
       `settings in ~/LeafPeekData/settings, data in ~/LeafPeekData`; the home folder is made with `pathlib`). It then calls
       `early.release(handler)` and adds the handler to the `leafpeek` logger. `stop` removes the handler.
     - When it gets None, it still calls `early.release(None)`.
   - `leafpeek/tools/run.py`: `play` calls `early.hold()` first. The new function `build(clips, record, leafpeek, folder)` makes:
     - the `Host`, with `settings_folder=leafpeek/"settings"`, `local=True` and
       `first_values=old_values(leafpeek/"overlay.json")`;
     - the `Watcher`, given `lambda: host.core_settings`;
     - the `Screen`, with `leafpeek/"overlay.json"`.
   - `leafpeek/host/diagnostics.py`: `Watcher(engine, clips, record=False, settings=dict)`. Recordings of moments are saved only
     while `record_moments` is on. Both kinds of picture are saved only while `debug_pictures` is on. A missing key counts as
     on. `Moments.of` and `Failures.of` are still called when nothing is saved, so they keep track of what was seen. `--record`
     still records everything.
   - Tests:
     - New `tests/test_run.py`:
       - criterion 14, both halves;
       - criterion 15's start half: with another data folder, the host's folder, the plugins' data folder, learned items, a
         debug picture and a capture all go there, while the settings, `overlay.json` and `plugins/` stay in the LeafPeek
         folder and nothing already there moves;
       - criterion 16: the problem is on standard error before `start`; after it the test log holds "started", then the
         where-line, then the problem, then later lines; the problem is not printed a second time, and nothing reaches the
         log after `stop`;
       - the `~` form;
       - releasing without a log, twice.
     - `tests/test_clips.py`: criterion 17, run with five combinations of the settings and `record`.
     - Red first: the `tests/test_run.py` tests failed before `build`, `where` and the start-up code existed. The criterion 17
       test passed on its first run, because the code had been written first, so the two settings checks were replaced with
       `True` on purpose. Three of its five cases then failed, and the code was put back.
10. **`leafpeek host-process`.** `leafpeek/host/process.py` calls `early.hold(echo=False)` after `logging.basicConfig` and
    before the `Host` is made. `basicConfig` already prints each line on standard error, so echoing would print every early
    line twice. The `Host` keeps the default `local=False`. `tests/test_host_process.py`: `Running` takes a `stderr`, and
    there is a new criterion 19 test:
    - the view and `core.yaml` hold only `text_size`;
    - the plugins' files are made;
    - a `setting` for `text_size` changes the file;
    - `setting` messages for `capture_delay`, `data_folder`, `record_moments` and `debug_pictures` are each answered with `E`
      and change nothing;
    - a bad value in `core.yaml` appears exactly once on standard error.

    Changing `echo=False` back to the default made this test fail.
11. **Documents and records.**
    - `docs/plugins.md`: a new "Settings" section covering the files, the declaration keys and name rules, `started` and
      `shown`, `plugin.settings` and `on_settings`, and the reserved name `core`. The manifest example now declares a setting,
      and the code example reads it. The protocol table gains `hello`'s `settings` and the `settings` message, plus "ignore
      messages you do not know". The data folder is described.
    - `docs/displays.md`: the settings folder and `local`; the view's `settings`, `started` and `shown`; the `setting`
      message; what `turn` and `text_size` now also write; the refusals; `host-process` and `local` settings.
    - `docs/design.md`: in 12.3, the settings message as built. In 12.5, settings no longer appear among the parts that "come
      later", a paragraph says what was built, and the settings window is noted as planned. Section 18 gains question 14 (review
      the `record_moments` and `debug_pictures` defaults before LeafPeek is first shared).
    - `README.md` ("Where recordings go") and `docs/recordings.md`: the LeafPeek folder and the data folder, and what
      `leafpeek run` saves by itself and the two settings that control it.
    - Capabilities and taxonomy: see "Records changed" below.
    - The part of step 11 about the 2026-12-03 item is the orchestrator's job, and was not done here.

## What the plan or spec got wrong

- **`settings.File` does not log its own problems.** The plan said `File` logs its problems and also returns them. The host is
  its only caller and logs them once, so `File` only returns them. Logging in both places would print each problem twice.
- **What a log line calls a YAML word used as a name.** YAML turns a name such as `on:` into `True` before the declarations
  are read. The log line therefore names it as "on, yes or true" (or "off, no or false", or "null"), not as the word the author
  typed.
- **A declaration key that no setting has gets that setting left out.** An example is `longest`, a limit that was removed
  from the spec. The spec does not say this; it is stricter than the spec, and it catches typing mistakes.
- **An empty settings file counts as one holding no values.** Every default is used, and at start the file is written again.
- **A deleted file must be missing at two checks in a row before it is written again.** An editor may delete the file for a
  moment while saving. The plan only said a deleted file is written again.
- **The restart note is logged at INFO level.** The note is "data_folder applies when LeafPeek next starts". Problems are
  logged as warnings. With Python's default levels, the INFO line does not reach standard error or the held lines. It does
  still reach the overlay's notice.
- **`hold()` takes an `echo` argument.** The plan said every held line is printed on standard error. `leafpeek host-process`
  already prints through `logging.basicConfig`, so it holds with `echo=False`. Whether to print is not decided by looking at
  the root logger's handlers, because pytest puts its own handlers there.
- **Criterion 15's start-half test checks some folders through private attributes.** It checks the plugins' data folder and
  the learned-items folder that way (`host._plugins.all[0]._folder`, `host.engine._learner.seen._folder`), instead of starting
  a plugin and the engine. The capture and the debug picture are really written. Starting everything would make the test much
  slower without checking more about where the folders are.
- **The plan's `build` gave no way to swap the `Host` class.** Criterion 16 is therefore tested on a `Host` subclass made
  directly, with `early.hold()` called first as `play` does, rather than through `run.build`.

## Records changed

- New capability `host/settings` (Supported), with subject `setting` and `app-and-extension-management`.
- `host/manage-apps`: its gap no longer says "have no settings"; the description now covers `started`, `shown` and `on: false`;
  `setting` was added to its subject.
- `tools/overlay`: the description now covers `record_moments`, `debug_pictures`, `text_size`, `capture_delay` and `shown`.
- `apps/displays`: the description now covers the view's settings and the `setting` message.
- `host/process`: the description now covers each player's settings in their folder, without `local` settings.
- New taxonomy terms `setting` and `data-folder` (Vocabulary).

## Test results (run just now)

- `.venv/bin/pytest -q`, the whole suite with every step's code in place, `tests/test_market_analyzer.py` included:
  **1319 passed, 4 skipped** in 277 s. The 4 skipped tests need the running game (`LEAFPEEK_LIVE`).
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", and it exited 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
- This project's `CLAUDE.md` has no Documentation Sync entries, so step 7 of the implement stage had nothing to check.

## Left for the orchestrator, and for QA

- **Narrow the 2026-12-03 item** (`2026-12-03-plugins-make-automatic-recordings-a-setting-and-use-one-name-for-apps-and-plugins`)
  to its naming half, one name for apps and plugins. The recordings setting it asked for now exists as `record_moments` and
  `debug_pictures`. Remove its `blocked-by` on this item. This is spec review 1, finding 12.
- **QA on the owner's Mac** follows the QA plan of 20261208T203206Z. It includes criterion 22's run of the suite after the
  owner moves the data folder.
- **Reading the code for criterion 20** is for review. The code here joins no paths by hand. Strings such as
  `settings/core.yaml` appear only in messages shown to the player.
