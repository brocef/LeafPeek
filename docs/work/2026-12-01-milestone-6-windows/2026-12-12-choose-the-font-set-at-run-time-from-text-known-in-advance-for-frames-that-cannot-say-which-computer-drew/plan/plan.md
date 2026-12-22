# Plan: `host-process` is told which system the browser runs on

Built in the worktree `told-browser`. Each step begins with its tests, seen failing. `tests/test_host_process.py` stays unedited.

## Steps

1. **A program can say where its pictures come from** (D1; criteria 1, 2 and 6).
   - `leafpeek/engine/inputs.py`: `PushInput(pictures_from=...)`, a property that can be set and refuses any other value.
   - `system_of` moves there from `leafpeek/tools/browser_share.py`, which imports it, since the host may not depend on a tool.
   - Tests: `tests/test_start_set.py`, `tests/test_browser_share.py`.
2. **A picture sent again keeps its letters** (D5; criterion 8).
   - `leafpeek/engine/loop.py`: `Engine.process` reads a picture that is `again` with the font set of the last picture it read.
   - Before step 3, so that no `B` can ever count a message twice.
   - Tests: `tests/test_host_process_server.py`, with `PushInput.pictures_from` set by hand there.
3. **The message `B`** (D2, D3; criteria 3, 4, 5 and 8).
   - `leafpeek/host/process.py`: the kind in `handle`, a method `_browser`, and the text at the top of the file. It uses `asked`,
     `_answer` and `_refuse` as they are.
   - Tests: `tests/test_host_process_server.py`: `Process.handle` by itself for each content; a real process for the job on Windows and
     then on a Mac, for the setting by hand, and with `--checking`; the largest message, with the others there.

## Documentation Sync

- `docs/displays.md`: the table, a section on `B`, and that the process must be updated before the server that sends it.
- `docs/design.md`: sections 5.5, 7.2, 9 and 13.
- `docs/compatibility.md`: the row on pushed pictures.
- `docs/capabilities/frames/push` and `host/process`, and `docs/taxonomy/host-process/description.md`, which lists the messages.
- `docs/release-notes/upcoming/`: a note, with the item's name.
- Not `README.md`, `examples/` or `docs/plugins.md`: none of them names what changes. Checked when the steps are done.

## Verification

- `tests/test_start_set.py`, `test_browser_share.py`, `test_host_process.py`, `test_host_process_server.py`, `test_engine.py`,
  `test_state.py`, `test_gains.py` and `test_no_fixed_sleeps.py`; `check-rules`; `tcw validate`.
- Nothing for the owner until a server sends `B`. That a share page's text reaches the process belongs to server part 4.
