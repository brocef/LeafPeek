# Implement round 1

Branch `port-in-use`, worktree `.claude/worktrees/port-in-use`. On a Mac, a LeafPeek server now refuses to start on a port that another
program already serves. Nothing changed in `leafpeek/platform/` or the dependencies.

## What was done

- **The check** (D1 to D5): `served` and `QuietServer._refuse_a_served_port` in `leafpeek/host/quiet_server.py`, called from
  `server_bind` before the bind, only where `SO_REUSEADDR` is set. No command changed: each prints today's line for a taken port.
- **Tests:** `tests/test_port_in_use.py`, 22 cases. Before the change, 21 failed.
  - The one that passed is the port that is only closing, which worked before. It fails when `SO_REUSEADDR` is never set.
  - The check was also broken on purpose, one part at a time: asked on Windows too, asked for port 0, the network address left out,
    a reset not counted, and the check's socket left open. Each made the test for that part fail.

## What the orchestrator asked to cover

- **Two servers on the same default port.** Searched: the documents, the printed messages, `tasks/`, `examples/`, `guides/`, `tools/`
  and `web/`. No setup runs two of them on one computer without `--port`, so nothing had to be corrected. The setups with two
  programs use `browser-share` (8772) beside `browser-app` (8770), or beside `browser-check --shared`, which opens no port.
  `docs/displays.md` now says that `run` and `browser-app` both use 8770.
- **A server bound again inside one program.** No LeafPeek command does that: each binds once and closes at its end. It happens in two
  places, both with the share, and both close the old socket (`Share.stop`) before the new one is made, so the check cannot reach it:
  - `tools/check_share_page.py:291` to `:299`. Read, not run: it opens a Chrome of its own.
  - the test of `tests/test_browser_share.py:318` to `:327`, which passes.
- **No connection left behind.** The check's socket is closed in every outcome, with a test for each.
- **LeafPeek's own server on the other side.** Its handler ends when the check closes its connection. The test sets `idle` to 600
  seconds and requires the end within 5.

## Results

- **Tests:** 790 passed, 0 failed, in one process: the files for this change, the web page, quiet server, browser share, browser
  check, run, ports, the command line (both files), the host, the web answers and the UI parts' host. The home-network tests are
  in the quiet server, web page and browser share files. The full suite was not run; the orchestrator runs it.
- `check-rules leafpeek/` exits 0. `tcw validate` reports 0 errors and 0 warnings.
- **Restart trial with the real code:** 80 of 80 immediate restarts of a small `QuietServer` server worked, 40 of them on all
  addresses, with event streams and idle connections left open. 36 of 36 restarts of the real commands worked.
- **The pairs of the spec with the real code:** 63 of 63 refused, with exit code 1 and one line.

## Records and documents

- `tools/plugins-web-page`: the sentence about a taken port.
- `README.md`, `docs/displays.md`, `docs/design.md` (section 5.5 and the review history), and a release note.
- `docs/compatibility.md` is unchanged: nothing its "Keeping this current" names has changed.

## What the plan or spec got wrong

Nothing that changed the design. Two notes:

- Criterion 3's test says which address answers, in place of a real listener on the network address, so it uses no network. The
  real case was tried by hand for the spec, with the same rule put on from outside.
- The plan named the documents for the sentence about a taken port, but not that `run` and `browser-app` share a default port.

## Autonomous decisions

Accepted by the orchestrator:

- **A program on IPv6 addresses only is not looked for.** LeafPeek still answers at the 127.0.0.1 address it prints;
  `http://localhost` may reach the other program.
- **Two starts at the same moment** can both find the port free, when one is on this computer only and the other on all addresses
  (6 of 30 tries in the spec's trial).
- **`run` and `browser-app --network` on one port are now refused,** where both ran before. The release note says so.

## For the owner

Two comments in `leafpeek/platform/__init__.py` are not exact, and were left because a change there waits for the owner:

- line 163 (`reuse_closing_ports`): "On a Mac it only lets a port left closing by an earlier run be used again". It also lets one
  program hold 127.0.0.1 and another all addresses of the port.
- line 172 (`bind_alone`): "Elsewhere it does nothing, since binding fails there anyway". On a Mac, binding fails only when both
  ask for the same addresses.

## Not checked

- Windows, where the check is off.
- A port held by another user's program.
- Whether macOS could ask for Local Network permission for a connection to the computer's own address.
