# Spec: browser-app, browser-check and browser-share say a port they cannot use in one line

## Capability changes

None. Each tool still does what its capability record says (`tools/browser-check`, `tools/browser-share`; `browser-app` is
covered by `tools/browser-share`'s body). Only what a tool prints when it cannot use its port changes, and that is not part of
any capability's wording. `capabilities.yaml` declares no changes.

## Problem

`leafpeek browser-app`, `browser-check` and `browser-share` each take `--port` and bind it without catching any error. Run
today on the Mac (Python 3.14, 2026-12-16), with the data folder pointed at a scratch folder:

- `--port 70000`: all three print a Python traceback ending `OverflowError: bind(): port must be 0-65535.` and exit 1.
- `--port <a port another program listens on>`: all three print a traceback ending `OSError: [Errno 48] Address already in
  use` and exit 1. So the port-in-use case is broken too, and is in scope (the request named only the range).
- `browser-app` also starts the host before it binds (`leafpeek/tools/browser_app.py:37` starts it, `:40` binds through
  `web_page.serve`), so a bad port first starts the plugins and writes `browser-app/logs`, `plugin-data` and `settings` in the
  data folder. That was seen in the scratch folder after the run above.
- `browser-share` registers its stop handler (`browser_share.py:219`) before it binds (`:220`, `Share` binds at `:112`).
- `browser-check` binds in `Check.__init__` (`browser_check.py:184`), called at `:240`. With `--shared` it opens no port at all
  (`:229-239`; `tests/test_browser_check.py::test_the_check_reads_from_a_kept_share_and_opens_no_port_of_its_own`).

`leafpeek run` already says both cases in one line on standard error and exits 1 before anything starts
(`leafpeek/tools/run.py:148-157`), tested by `tests/test_run.py::test_a_port_out_of_range_is_one_line_and_starts_nothing` and
the port-in-use test just above it.

A second, Windows-only defect sits in the same lines. `browser-check` and `browser-share` bind with the standard library's
`ThreadingHTTPServer` and `QuietServer`, which set `SO_REUSEADDR`. On Windows that option lets a second program bind a port
another is already listening on, without an error (the reason `web_page._PageServer` uses `platform.reuse_closing_ports` and
`platform.bind_alone`, `leafpeek/host/web_page.py:114-122`, `leafpeek/platform/__init__.py:135-149`). So on Windows these two
tools would not report a port in use at all; they would share it silently. This is an assumption carried from the overlay
opt-in item's plan (decision 4), not measured for these two tools; the Windows build confirms it.

A smaller defect, in `leafpeek run` as well: for a port in use it suggests `--port {port + 1}` (`run.py:156`), which for
65535 suggests 65536, itself out of range.

## Goals

1. All three tools say a port outside 0 to 65535 in one line on standard error, and exit 1, before starting anything.
2. All three say a port in use in one line on standard error, and exit 1, before starting anything.
3. On Windows, `browser-check` and `browser-share` refuse a port another program listens on, as `leafpeek run` and
   `browser-app` already do, so that goal 2 holds there too.
4. Every suggested `--port` number in these messages, in all four commands, is itself from 0 to 65535.

## Non-goals

- `browser-check --shared` opens no port, so it does not check `--port` at all; it keeps today's behaviour.
- The `--share` address (where a reader finds `browser-share`) is not checked here; a bad one already gives "Nothing answers"
  or the reader's own retrying.
- The Mac case of a program listening on all addresses of a port not stopping a bind to 127.0.0.1 has its own item
  (`2026-12-16-on-the-mac-a-program-listening-on-all-addresses-...`); not touched here.
- Other errors while running (after the port is bound) are unchanged.
- No change to the default ports (8770, 8771, 8772) or to `run`'s messages beyond goal 4.

## Design

- **Check order, per tool**: the range check first; then bind; only then anything else (the host, a stop handler, the browser,
  the data folder). For `browser-app` that means binding with `web_page.listen` before `host.start()` and calling
  `web_page.start` once the host has started, as `run` does.
- **Messages** follow `run`'s shape: one line naming the port, the reason (for the range, "a port is a number from 0 to 65535";
  for a port in use, the system's reason and that another program, perhaps another LeafPeek, is using it), and a suggested
  `--port` with another number. For the range, the suggestion is the tool's own default port. For a port in use, it is the
  next port up, or the one below when the port is 65535. Whether the four commands share one helper for this is for the plan.
- **Windows binding**: `browser-check`'s and `browser-share`'s servers bind the way `web_page._PageServer` does
  (`reuse_closing_ports` for `allow_reuse_address`, `bind_alone` before binding). On the Mac nothing changes. Where that code
  lives (for example moving it into `leafpeek/host/quiet_server.py`) is for the plan.
- **Overlap**: the item "Make the test suite fast" (at implement) also changes `browser_check.py` and its tests; whichever
  lands second merges.

## Acceptance criteria

Each criterion holds for each of `browser-app`, `browser-check` (without `--shared`) and `browser-share`, unless it says
otherwise. "One line" means standard error, stripped, has exactly one line, and contains no `Traceback`.

1. With `--port 70000`, `--port 65536` and `--port -1`: exit code 1; one line on standard error that contains the port as typed
   and `65535`; nothing on standard output.
2. With `--port` set to a port another socket on 127.0.0.1 is listening on: exit code 1; one line on standard error that
   contains the port and `--port`; nothing on standard output.
3. In the cases of criteria 1 and 2, nothing starts: `browser-app` starts no host (no `Host.start` call, and nothing is written
   in the data folder); `browser-share` leaves no stop handler registered; no tool opens the browser (`webbrowser.open` is not
   called).
4. Every `--port N` suggested in those messages has 0 <= N <= 65535; in particular, a port in use at 65535 does not suggest
   65536. This also holds for `leafpeek run`.
5. `browser-check --shared --port 70000` behaves as without `--port` (no port message; it says nothing answers at the share
   when none runs).
6. On Windows: `browser-check` and `browser-share` started on a port another program listens on fail as in criterion 2,
   rather than starting. Tested on Windows only, as `tests/test_web_page.py` tests `bind_alone`'s Windows half.
7. Tests for criteria 1 to 5 exist beside the existing ones (`tests/test_browser_check.py`, `tests/test_browser_share.py`, and
   for `run`, `tests/test_run.py`) and pass on the Mac and on Windows; the full suite and `leafpeek check-rules leafpeek/` pass.

## Risks

- `browser-app` binding before starting the host changes the order of its start-up. A reader started while the port is bound
  but the host not yet started gets no answer until `web_page.start`; this is the same window `run` already has.
- Turning `SO_REUSEADDR` off on Windows means a port left closing by an earlier run may be refused for a short while there.
  `run` and `browser-app` already accept that; the message then says to try another port.
- Merging with the test speed-up item, which edits the same files.
