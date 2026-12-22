# Plan: server part 1, the host process for a server

The spec beside this one decides what is built; its criteria are named here as C1 to C24. Every step begins with its tests, seen failing for
the reason given, and ends with the named test files passing and a commit. Steps 1 to 3 change nothing a program can notice.

Run tests from the worktree with `/Users/brian/Projects/LeafPeek/.venv/bin/pytest`. New tests wait on messages, events or a program's end,
never on a fixed pause.

## Files

| File | Change |
|---|---|
| `leafpeek/engine/inputs.py` | `PushInput.submit` returns the pixels it took |
| `leafpeek/host/hide.py` (new) | `Hide`; a file of its own, so that `logs.py`, which `web-controls` changes too, changes little |
| `leafpeek/host/logs.py` | `Lines` and `LogFile` take a `Hide`; `started_line` can be short; `line` says whose line it is |
| `leafpeek/host/plugins.py` | a held plugin; `Hide` for plugin logs and `problem` events |
| `leafpeek/host/host.py` | `checking`, `begin()`, `hide_computer` |
| `leafpeek/host/process.py` | `R`, `S`, the asked `M`, `D`, `about`, `--checking`, the check of `TZ` |
| `tests/test_host_process_server.py` (new) | everything that runs a real process, and `Process.handle` by itself |
| `tests/test_hide.py` (new) | `Hide`, the search for leaks, the list of places that ask about the computer |
| `tests/test_host.py`, `tests/test_engine.py` | new tests only, at the end |

No existing test is edited. New files keep clear of `web-controls`, which adds lines to `tests/test_host_process.py` and `tests/test_logs.py`.

## Steps

1. **`submit` returns what it took.** `tests/test_engine.py`: `submit` of a PNG returns read-only pixels equal to what `next` gives; of an array, its own
   copy; giving them back with `again=True` gives an observation marked `again`; a refused picture still raises `ValueError`. Fails: it returns
   `None`. Then `leafpeek/engine/inputs.py`: the return value, also when a newer picture overtook this one, and its docstring.

2. **`Hide` by itself** (C18). `tests/test_hide.py`, with a table of texts and what each becomes, for Mac, Linux and Windows paths, in both forms (every line; LeafPeek's own
   lines). The hostile texts are a test marked `timing`. Fails: there is no `Hide`. Then `leafpeek/host/hide.py`:
   - `Hide(folders)`, with `folders` as pairs of path and name; called with a text and `theirs=False`.
   - Known folders are one pattern, longest first, whose parts are joined by up to four slashes of either kind; no part of it may repeat inside another repetition. Each folder is in it in
     every form the spec lists, the one with `~` included.
   - The rest is one reading from left to right: a pattern finds the next place where a path starts (or a web address, or one of the names above, which are passed over), and a second one finds
     its end. Quotes are never paired. What follows the last slash is kept as it is, so an ending such as `:98:` stays.
   - The table holds the review's texts (C18), each seen to leak with the author's trial script.
   - `Hide.for_host(folder, plugins)` gathers the folders of the spec's table (`sys.prefix`, `sys.base_prefix`, `sys.exec_prefix`, `sys.executable`,
     `sysconfig.get_path` for `stdlib`, `platstdlib`, `purelib` and `platlib`, `PACKAGE`, the home folder), each as given and resolved.
   - `Hide.legend()`: the line that says which folder each name stands for.

3. **Logs and hosts that hide** (C15 in part, C17, C19). `tests/test_hide.py`, with a `Host` in the test: the first line of `core.log`; no line with the folders; a cleaned traceback
   while standard error has the full one; a settings error in `view()`; an engine made to raise, for the notice and the `problem` event a plugin receives; a plugin's own lines with step
   1 only; and without `hide_computer`, today's two lines. Fails: `Host` does not know the argument. Then:
   - `logs.py`: `Lines(plain, hide)` cleans the message before the cut and the traceback after it, and never writes cleaned text into the record. `LogFile(…, hide=None)`.
     `line(text, theirs=False)` marks a plugin's own line. `started_line(what, short=False)`.
   - `plugins.py`: `Plugins` and `Running` take `hide`; `_read_errors` marks its lines as the plugin's; `Running.step` cleans the text of a `problem` event.
   - `host.py`: `Host(hide_computer=False)` makes the `Hide`, gives it to its logs and plugins, and uses it in `view()` for each notice and `problem`. `start()` prints the full first
     line, the folders' line and the legend on standard error when it hides.

4. **Held plugins and `begin()`** (C10, C11 and C14 without the process). `tests/test_host.py`: with `Host(checking=True)`, plugins are off in the view, none is subscribed, and no
   `plugin-data/` is made, also after a `turn` on and after the settings file changes; `begin()` starts those saved as on, after a `turn` queued before it; a second `begin()`, and one on a host
   that is not checking, raise `ValueError`; `send({"type": "start"})` is refused; `begin()` then `stop()` at once leaves no program running. Fails: no such argument. Then:
   - `plugins.py`: `Running(held=True)` has `on` false and no subscription; `turn` does nothing while held; `release()` lets go and, if its `started` is on, turns it on and subscribes it at once.
   - `host.py`: `begin()` checks and clears the flag, and puts an object of its own, not a message, in the queue; `_handle_messages` releases every plugin when it meets it, so that all are
     subscribed before the step that starts the first program. A test counts the subscriptions at the first start.

   This is the riskiest step for programs of today, so it comes alone, before any message uses it.

5. **Answers** (C4 to C8). `tests/test_host_process_server.py`: a table of contents of `M` with the exact answer of each, through `Process.handle`; two equal `ask`s; the 2 MB refusal; the
   messages of today with today's answers and only `about` added; the three things that end the process. Fails: an asked `M` gets an `E`, and no `E` has `about`. Then `leafpeek/host/process.py`:
   - `_asked(content, keys)` returns the `ask` and the object, or raises `Refused(text, ask)`; `S`, the asked `M` and later `B` use it.
   - `_taken(ask, reason=None)` writes `D`; `_refused(kind, text, ask=None)` writes `E`; both cut the text.
   - The module's docstring names the new kinds.

6. **`R`** (C1 to C3). In the same test file: with the engine's input read by the test, `P` and three `R`; the three cases of `E`, and `R` taken again after a good `P`; with a real engine, the held level
   (`frame_with("level-40")` and `"level-41"`, as in `tests/test_engine.py`) and one gain message (`gain_picture()` of `tests/test_browser_share.py`, read with `font_set="windows"`, after the same picture without the
   message: a message in an engine's very first picture is never told, so the test would prove nothing) told once. Fails: `R` ends the process. Then `process.py`:
   `self._last` is set from `submit` when a `P` is taken and is `None` once one is refused.

7. **`--checking` and `S`** (C9 to C14 with a real process). Fails: the option is unknown. Then `process.py`: the option, `Host(checking=…)`, and `S`, which calls `host.begin()` and then writes `D`. Plugins for the
   tests: `tests/plugins/counter` and `tests/plugins/good`, given with `--plugins`. A test that clicks waits for the plugin's drawing first: a click right after `S` is lost.

8. **The process hides** (C15, C16, C20). `tests/test_hide.py`: the search for leaks with a real process, using `tests/plugins/broken_command`, `tests/plugins/crashes` and a plugin folder with a broken `plugin.yaml`,
   written by the test, in folders with markers in their names, the player's folder inside the home folder; one plugin has an apostrophe in its title, and one a page that cannot be read, asked for
   with `G`. It first checks that its own search finds a marker in a log made without hiding. Then the list of places that ask about the computer, read with `ast`. Fails: the
   log holds the paths. Then `process.py` passes `hide_computer=True` and cleans the `problem` of the answer to a `G`. Last, a search by hand for ways past it: every log call and view text a host process can
   reach, odd titles and folder names, `~`, links, Windows forms. Whatever is found goes into C16's or C18's test, or into the spec as open.

9. **`TZ`** (C21, C22; skipped on Windows). Fails for `XXX-24` (it starts, and writes no log). The Tokyo and `Nowhere/Bad` tests pass at once: they keep what works, and the implement round says so. Then
   `process.py`: the check of 13 moments, before the `Host` is made, ending with code 2.

10. **Merging.** `git merge-tree --write-tree` with `main` and, if it is not merged yet, `web-controls` shows no conflict. If `web-controls` is on `main` by then, merge `main` and run both sets of tests.

## Documentation Sync

One block, after step 10. Every entry was looked at; those not listed do not fire.

- `docs/displays.md` [Public-Display-API] (C23): in "A host in a process of its own", the message table, a paragraph each for answers, checking, `TZ` and what logs hide, that standard error must be read all the
  time, and what a server passes. In "The host", `checking`, `begin()` and `hide_computer`, and that `submit` returns the pixels.
- `docs/design.md` [Design-Decision]: section 5.5 (`submit`'s return value), 7.2 (a host process repeats only a picture that was taken), 12.5 (checking; what a player's logs hide), 13 (the command's line), and dated
  lines in the review history.
- `docs/plugins.md` [Public-Plugin-API]: in "Logs", that on a server known folders are written as names, in the plugin's own lines too, and that its times are in the player's time zone.
- `README.md` [Public-Engine-API]: only if its text says what `submit` returns. [Public-CLI-API] fires for `--checking`, but the README only names `host-process` and links to `docs/displays.md`: no change.
- `docs/release-notes/upcoming/2026-12-20-server-part-1-the-host-process-for-a.md` [User-Visible]: under `## New`, one note for people whose program drives `leafpeek host-process`.
- `docs/capabilities/host/process/` and `docs/taxonomy/host-process/`: their descriptions, as `capabilities.yaml` declares.
- `docs/compatibility.md` does not fire: no way pictures arrive and no reader's limit changes.

## Verification

- The files `tests/test_host_process_server.py`, `test_hide.py`, `test_host_process.py`, `test_logs.py`, `test_host.py`, `test_engine.py`, `test_browser_share.py`, `test_os_boundary.py`, `test_no_fixed_sleeps.py` and `test_cli_openblas.py`
  pass; then `python -m leafpeek check-rules leafpeek/` and `tcw validate`. The orchestrator runs the full suite.
- `git diff --stat` names nothing under `leafpeek/platform/` and no list of dependencies.
- **Not checked by tests:** Linux (part 3 runs it in its container) and Windows (`TZ`; a real process that hides). The implement round says so.
- **By reading:** the reviewer compares the message table in `docs/displays.md` with the spec's, and reads the logs of one run as the QA plan's point 4 says.

## Which step meets which criterion

| Criteria | Steps |
|---|---|
| C1 to C3 | 1, 6 |
| C4 to C8 | 5 |
| C9 to C14 | 4, 7 |
| C15 to C20 | 2, 3, 8 |
| C21, C22 | 9 |
| C23, C24 | Documentation Sync, Verification |
