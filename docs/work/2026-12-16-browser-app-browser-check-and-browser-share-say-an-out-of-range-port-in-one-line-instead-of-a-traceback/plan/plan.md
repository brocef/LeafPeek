# Plan: browser-app, browser-check and browser-share say a port they cannot use in one line

## Who builds it, and where

An agent on the owner's Windows PC builds this. TCW is not installed there, so it works on a Git branch, runs the tests with
`.venv\Scripts\pytest`, and pushes the branch. The Mac reviewer runs `tcw validate`, the Mac test run and the merge.

Start from an up-to-date `main`:

```
git switch main
git pull
git switch -c port-checks
```

Each step below writes its tests first, runs them and sees them fail, then changes the code and sees them pass. Run the
whole suite after each step: `.venv\Scripts\pytest`. Commit after each step with a plain-language message (no co-author
lines). Write tests that pass `--port -1` as `--port=-1`, as `tests/test_run.py` does, so that the argument reader does not
take `-1` for an option.

## Step 1: one helper for the two messages, and `run` never suggests a port past 65535

**Creates** `leafpeek/tools/ports.py`, standard library only (so importing `leafpeek.cli` stays light), with two functions:

- `out_of_range(port, what, default) -> str | None`: None when `0 <= port <= 65535`; otherwise the line
  `f"{what} on port {port}: a port is a number from 0 to 65535; start with --port and another number, for example --port {default}."`
- `in_use(port, what, error: OSError) -> str`: the line
  `f"{what} on port {port}: {error.strerror or error}. Another program, perhaps another LeafPeek, is using it; start with --port and another number, for example --port {other}."`,
  where `other` is `port + 1`, or `port - 1` when `port` is 65535.

**Changes** `leafpeek/tools/run.py` `_run` to use both, with `what = "LeafPeek cannot show its page"` and
`default = PAGE_PORT`. The wording `run` prints today does not change, except the suggested number at 65535.

**Tests first**:

- New `tests/test_ports.py`: `out_of_range` is None for 0, 8770 and 65535, and for 70000, 65536 and -1 is one line containing
  the port and `65535` and `--port <default>`; `in_use` suggests `--port 8771` for 8770 and `--port 65534` (never `65536`)
  for 65535. These fail first because the module does not exist.
- `tests/test_run.py`: a new test `test_a_port_in_use_at_65535_suggests_a_port_that_exists` monkeypatches `web_page.listen`
  to raise `OSError(errno.EADDRINUSE, "Address already in use")` and runs with `--port 65535`; standard error is one line
  containing `--port 65534` and not `65536`, and the host is not started (spy on `run.Host.start` as the tests beside it do).
  It fails first because today's message says `--port 65536`.

**Done when**: those tests and the existing `test_a_port_in_use_is_one_line_and_starts_nothing` and
`test_a_port_out_of_range_is_one_line_and_starts_nothing` pass. Covers acceptance criterion 4 for `run`.

## Step 2: every LeafPeek server binds the way the web page's does

**Changes** `leafpeek/host/quiet_server.py`: `QuietServer` takes over what `web_page._PageServer` holds today,
`allow_reuse_address = platform.reuse_closing_ports()` and a `server_bind` that calls `platform.bind_alone(self.socket)` before
binding. Update its docstring to say both things it does. It imports `leafpeek.platform`, not the host or the share.
`leafpeek.platform` loads NumPy; that is fine only because importing `leafpeek.cli` loads neither it nor `quiet_server`
(measured 2026-12-16), and `tests/test_cli_openblas.py` fails if that changes, so it must still pass.

**Changes** `leafpeek/host/web_page.py`: remove `_PageServer`; `listen` returns `QuietServer(("127.0.0.1", port), Handler)`.

**Changes** `leafpeek/tools/browser_check.py`: `Check` binds with `QuietServer` instead of `ThreadingHTTPServer` (drop the
import that is no longer used). `browser_share.py` already uses `QuietServer` and needs no change in this step.

**Tests first**:

- `tests/test_browser_check.py`: `test_a_second_check_on_the_same_port_is_refused` (a `Check` on port 0, then a second
  `Check` on its port raises `OSError`; close both), and the same in `tests/test_browser_share.py` for `Share`. On the Mac
  these pass before the change (the Mac refuses anyway); **on Windows they must fail before the change and pass after**:
  record both results in the step's commit message. This is acceptance criterion 6.
- `tests/test_web_page.py`: `test_every_leafpeek_server_keeps_its_port_to_itself`: `web_page.listen(0)`,
  `browser_check.Check(tmp_path, 0).server` and `Share(port=0).server` are all `QuietServer` instances, and
  `QuietServer.allow_reuse_address == platform.reuse_closing_ports()`. Close each server. This fails first on both systems,
  because `Check` uses `ThreadingHTTPServer`, so the Mac reviewer can see the change too.

**Watch**: `tests/test_browser_share.py::test_a_reader_follows_the_share_through_stops_and_restarts` binds a new `Share` on
the port the last one just closed. Without `SO_REUSEADDR` Windows may refuse that for a short while. If it fails on Windows
after this step, do not weaken the test or the binding: stop and report it with the error (the spec's second risk).

**Done when**: the full suite passes on Windows. `leafpeek run` and `browser-app` keep refusing a port in use
(`tests/test_web_page.py`'s existing tests).

## Step 3: browser-check

**Changes** `leafpeek/tools/browser_check.py` `_run`, only in the branch without `--shared` (that branch is untouched, so
`--port` is not read there): first `ports.out_of_range(args.port, "browser-check cannot show its page", 8771)`; if it gives a
line, print it to standard error and return 1. Then `Check(folder, args.port)` inside `try`/`except OSError`, printing
`ports.in_use(...)` to standard error and returning 1. Only then `check.start()` and `webbrowser.open`. Nothing writes the
data folder before a picture arrives (`Results.add` makes the folder), so there is nothing else to move.

**Tests first** in `tests/test_browser_check.py` (call `browser_check.main([...])`; spy on `browser_check.webbrowser.open`
with monkeypatch so that no browser ever opens):

- `test_a_port_out_of_range_is_one_line_and_opens_nothing`, for `70000`, `65536` and `-1`: returns 1; standard error,
  stripped, is one line containing the port as typed and `65535`, with no `Traceback`; standard output is empty; the spy was
  not called.
- `test_a_port_in_use_is_one_line_and_opens_nothing`: a `socket.socket()` bound to `("127.0.0.1", 0)` and listening, as in
  `tests/test_run.py`; `--port <its port>`; returns 1; one line containing the port and `--port`; empty standard output;
  spy not called.
- `test_a_shared_check_ignores_the_port`: as `test_the_check_says_when_no_share_is_running`, with `--port 70000` added:
  returns 1, standard output says `leafpeek browser-share`, standard error has no port message.

**Done when**: those pass; criteria 1, 2, 3 and 5 for `browser-check`.

## Step 4: browser-share

**Changes** `leafpeek/tools/browser_share.py` `_run`, in this order:

1. `ports.out_of_range(args.port, "browser-share cannot show its page", PORT)`: print to standard error, return 1.
2. `share = Share(args.port)` inside `try`/`except OSError`: print `ports.in_use(...)` to standard error, return 1.
3. Then, as today, `stops = platform.stop_requests()` and `stops.handle(...)`, then `share.start()`.

The share answers nobody until `share.start()`, so "it answers only once its stop handler is in place" still holds
(`test_the_share_stops_cleanly_when_asked_to_stop`). Keep the comment on `stops.handle` true. Do not call `share.stop()` for a
share that was never started: `shutdown` waits for a serving loop that never began (as `run.py`'s comment says).

**Tests first** in `tests/test_browser_share.py`, calling `browser_share._run(argparse.Namespace(port=...))`, with
monkeypatch spies on `browser_share.webbrowser.open` and on `browser_share.platform.stop_requests` (a stand-in whose `handle`
and `ignore` record their calls):

- `test_a_port_out_of_range_is_one_line_and_starts_nothing`, for 70000, 65536 and -1: returns 1; one line with the port and
  `65535`, no `Traceback`; empty standard output; neither spy called.
- `test_a_port_in_use_is_one_line_and_starts_nothing`: a listening socket's port; returns 1; one line with the port and
  `--port`; empty standard output; neither spy called.

**Done when**: those pass and `test_the_share_stops_cleanly_when_asked_to_stop` still passes; criteria 1, 2 and 3 for
`browser-share`.

## Step 5: browser-app binds before it starts the host

This changes the order of start-up, so it comes last, once the helper and the binding are settled.

**Changes** `leafpeek/tools/browser_app.py`: import `from leafpeek.host import web_page` instead of `serve` (`serve` stays in
`web_page.py`; `examples/web_page.py` and tests use it). `_run` becomes:

1. `ports.out_of_range(args.port, "browser-app cannot show the plugins' page", 8770)`: print to standard error, return 1.
2. `server = web_page.listen(args.port)` inside `try`/`except OSError`: print `ports.in_use(...)`, return 1.
3. Then `host_for(...)`, the stop handler, `host.start()`, `web_page.start(server, host)`, the "Reading the game" line and the
   wait, as today.
4. `finally`: `server.shutdown()` only if `web_page.start` ran (a list or flag set after it, as `run.py` does with
   `serving`), then `server.server_close()` always; then `host.stop()` and `stops.ignore()` as today, only for what was
   started. A failure in `host.start()` must still close the server.

**Tests first** in `tests/test_browser_share.py` (where `browser_app`'s tests already are), calling
`browser_app._run(argparse.Namespace(port=..., share="127.0.0.1:1"))` with a spy on `browser_app.Host.start` and the
`data_folder` fixture:

- `test_the_app_s_port_out_of_range_is_one_line_and_starts_nothing`, for 70000, 65536 and -1: returns 1; one line with the
  port and `65535`; empty standard output; `Host.start` not called; the data folder does not exist or is empty.
- `test_the_app_s_port_in_use_is_one_line_and_starts_nothing`: a listening socket's port; the same checks, with `--port` in
  the line.

**Done when**: those pass and `test_the_app_writes_only_in_its_own_folder_and_saves_when_asked_to_stop` (which runs the real
command and reads its page) still passes; criteria 1, 2 and 3 for `browser-app`.

## Step 6: Documentation Sync

Every documentation entry was checked against this change:

- `docs/release-notes/upcoming/<folder>.md` — **[User-Visible] fires.** Create
  `docs/release-notes/upcoming/2026-12-16-browser-app-browser-check-and-browser-share-say-an-out-of-range-port-in-one-line-instead-of-a-traceback.md`
  with one note under `## Fixed`, in words for players: the three browser commands now say in one line when they cannot use
  the port they were given (a number that cannot be a port, or a port already in use) and start nothing, instead of printing
  a long error; on Windows they no longer start quietly on a port another program already uses; and no command suggests a
  port number above 65535.
- `README.md` (all three entries) — does not fire: no command or option is added, removed, renamed or changes what it does,
  and no exported Python name changes.
- `examples/`, `examples/web_page.py` — do not fire: `web_page.serve` and `listen` keep their names, arguments and results.
- `docs/displays.md` — does not fire: the web page, its messages and the tools' behaviour once running are unchanged; it
  does not describe start-up errors.
- `docs/design.md` — does not fire: binding alone on Windows was decided in the overlay opt-in item; this applies it to two
  more servers.
- `docs/compatibility.md` — does not fire: no system, window size or reader limit changes; the Windows port refusal is not a
  row there.
- `CONTRIBUTING.md`, `AGENTS.md`, `docs/plugins.md`, `docs/recordings.md`, `docs/game-data.md`, `docs/items.md` — do not
  fire: nothing in how people or agents work, plugins, recordings, tables or item pictures changes.

## Step 7: final checks and push (Windows)

```
.venv\Scripts\pytest
.venv\Scripts\leafpeek check-rules leafpeek\
git push -u origin port-checks
```

Both must pass (check-rules exits 0). Then report to the orchestrator: the commits, the full test result, and the step 2
before-and-after result of the two "second server on the same port" tests on Windows.

## Verification beyond the tests

- **Windows only (the builder):** criterion 6, through the step 2 tests failing before and passing after, and the QA plan's
  scenario 2 by hand: with `leafpeek browser-share` running, a second `browser-share`, then `browser-check --port 8772`, then
  `browser-app --port 8772`, each give the one line and open no browser window.
- **Mac (the reviewer):** `git fetch`, check out `port-checks`, run `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules
  leafpeek/` and `tcw validate`; run QA scenarios 1 and 3 by hand (`LEAFPEEK_DATA` pointed at an empty scratch folder,
  `leafpeek browser-app --port 70000` leaves it empty).
- **Not testable in the suite:** a real port 65535 in use, since a test cannot rely on that port being free to take; the
  step 1 tests cover the suggestion through the helper and through `run` with a stand-in error.
- **Merge:** the item "Make the test suite fast" also changes `browser_check.py` and `tests/test_browser_check.py`. Whichever
  lands second merges by hand on the Mac, keeping both changes, and runs the full suite again.

## Acceptance criteria covered

| Criterion | Steps |
| --- | --- |
| 1 (range, one line) | 3, 4, 5 |
| 2 (port in use, one line) | 3, 4, 5 |
| 3 (nothing starts) | 3, 4, 5 |
| 4 (no suggestion past 65535, `run` too) | 1 |
| 5 (`--shared` ignores `--port`) | 3 |
| 6 (Windows refuses a port in use) | 2, Verification |
| 7 (tests, suite, check-rules) | every step, 7 |
