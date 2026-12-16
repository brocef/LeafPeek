# Implement, round 1

The first round, so it answers no rejection. It builds the six steps of the plan, accepted in the comment of
2026-12-16T18:43:14Z. The work is on branch `worktree-agent-a427df6453da1fbd5`, in the worktree
`.claude/worktrees/agent-a427df6453da1fbd5`.

## What was done

1. **The page's server is bound first (step 1).** `leafpeek/host/web_page.py`: `Handler` is at module level and reads the
   host from its server; `listen(port)` binds and raises `OSError` for a port in use; `start(server, host)` starts
   answering and prints the address; `serve()` does both, as before. `_PageServer` keeps the port to itself on Windows.
   The new `tests/test_web_page.py` failed first (`AttributeError`, no `listen`), then passed.
2. **`play()` without the overlay (step 2).** `leafpeek/tools/run.py`: `play(..., overlay=True)`; without the overlay, `watch()`
   steps the Watcher, waiting `between_steps()` (`STEP = 0.1` seconds) between steps, and `_tell()` prints a failed save
   once on standard error. The startup line says only "Ctrl+C stops it" then. Five new tests in `tests/test_run.py` failed
   first (no `between_steps`). To check they test the behaviour and not only the name, `_tell` was broken to print every
   time (the notice test went red), and the loop was made not to step the Watcher (the stepping, `--record` and moment
   tests went red); both were put back.
3. **The command (step 3).** `--overlay`, `--port` (default 8770), and `--page` kept, hidden from `--help`, changing nothing.
   `_run` binds the port before anything starts; a port in use gives one line on standard error naming the port and
   `--port`, exit code 1. The server is shut down only if it started, and always closed. Eight new tests (through
   `leafpeek.cli.build_parser()` and `run._run`, all with `--port 0` or a spy) failed first (`unrecognized arguments`),
   then passed. `tests/test_cli_openblas.py`'s `run --page` still parses.
4. **The capability records (step 4).** New `tools/plugins-web-page`, Supported, Subject `host` and `app`. Changed
   `tools/overlay`, `tools/settings-window`, `tools/development-tasks` and `tools/development-reports`, as the spec says.
   The taxonomy does not change.
5. **Documents (step 5).** README (Quick start, On Windows, the Market Analyzer, the commands table), CONTRIBUTING
   (the owner's commands with `--overlay`, and the panel on the page without it), `docs/displays.md` (lines 5, 118, 123),
   `docs/plugins.md` (line 5, 332), `docs/recordings.md` (line 9, Collection tasks, the guide-or-task note, Reports),
   `docs/design.md` (12.5, the stop paragraph, the three-ways table and its note), `docs/compatibility.md` (a note on both
   "Overlay on the game" rows), and the release note
   `docs/release-notes/upcoming/2026-12-16-leafpeek-run-shows-the-web-page-by-default-and-draws-the-overlay-only-when-asked-with-overlay.md`.
   AGENTS.md, examples, docs/game-data.md and docs/items.md: not fired, as the plan's table says. Criterion 14's grep
   finds only the README's line saying `--page` is still accepted.
6. **All checks (step 6).** See below. The first full run failed one test (see the next section), fixed in commit
   a48f7dcf.

## Test result

Run just now, after the last code change: `pytest` from the worktree, `4140 passed, 112 skipped in 1041.35s`.
`tcw validate`: 0 errors, 0 warnings, 0 unresolved. `leafpeek check-rules leafpeek/`: exit 0.

## What the plan or spec got wrong

- **Plan decision 4 put Windows code outside the platform layer.** The first full run failed
  `tests/test_os_boundary.py::test_system_specific_code_is_only_in_the_platform_layer_or_on_the_list` on two `sys.platform`
  checks in `web_page.py`. The choice is now `platform.reuse_closing_ports()` and `platform.bind_alone(sock)` in
  `leafpeek/platform/__init__.py`, a file the plan did not name, with a test of the Mac half. The plan says so under
  Plan decision 4.
- **Step 3's criterion 10 test could not do both things the plan asked.** It asked the spy on `listen` to answer with
  `listen(0)` and also that the address line name 8771. The line names the port actually bound, so the test checks only
  that `listen` was asked for 8771.
- The moment test replaces `Moments.of` on the class rather than on the Watcher's own `_moments`, since the Watcher is
  made inside `play()`. Same check.

## Records changed

New `leafpeek.capabilities/tools/plugins-web-page`; changed `tools/overlay`, `tools/settings-window`,
`tools/development-tasks`, `tools/development-reports`. No taxonomy change.

## Still to check on Windows

`.venv\Scripts\pytest tests/test_web_page.py tests/test_run.py`: the second-server test is the only check of
`bind_alone` on Windows. By hand: `leafpeek run`, then Ctrl+C, and again with Ctrl+Break.
