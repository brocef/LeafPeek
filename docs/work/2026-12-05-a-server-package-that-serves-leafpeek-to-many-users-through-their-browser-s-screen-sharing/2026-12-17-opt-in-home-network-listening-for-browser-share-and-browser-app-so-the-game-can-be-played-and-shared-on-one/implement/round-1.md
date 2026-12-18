# Implement round 1

The work is on the branch `worktree-agent-abe8851b0a3120537`, in the worktree
`.claude/worktrees/agent-abe8851b0a3120537`, five commits after `main` at 507d928e. It is not merged.

This round answers no rejection; it is the first. It follows the plan as revised after plan review round 1 (comment
20261218T012956Z), and it applies the ten build instructions of plan review round 2 (comment 20261218T014258Z), the
optional tenth included.

## What was done, step by step

Each step's tests were written first and seen to fail, usually on a missing name. After each step, the change was taken
out on purpose to check that the new tests then fail:

- the peer check (`verify_request` always True: 14 tests fail);
- the bind (`bound` always on `HERE`: the bind test fails);
- the extra `Host` name, removed and then widened (a page test fails each way);
- the reader's "once per reason" rule, and the look at an error's cause (one test fails each);
- the repeated option without `action="extend"`;
- the share's "another computer may only GET /latest", its "only this computer may POST", and its list being passed on
  (each fails a share test).

1. **The rules, in `leafpeek/host/quiet_server.py`.**
   - New names, as the plan gives them: `HERE`, `EVERYWHERE`, `LOOPBACK`, `HOME`, `home_address`, `this_computer`,
     `network_list`, `who`, `network_address` and `bound`. Two text constants were added, `NOT_FOUND` and
     `NOT_AN_ADDRESS`.
   - `own_host` and `own_post` take `also`.
   - `QuietServer` gained:
     - `peers`;
     - `peer` and `arrived_at`;
     - a `verify_request` that never raises, and asks the system nothing beyond `client_address`;
     - `names`, which asks for `arrived_at` only when there is a list, and takes an `OSError` there as "no extra name".
   - Tests are in `tests/test_quiet_server.py`. Its old cases are unchanged.
2. **The plugins' page, in `leafpeek/host/web_page.py`.** `listen(port, peers=())` goes through `bound`. `Handler._allowed`
   replaces `_own` and the separate `own_post` call. `start` prints D7's line when there is a list. `serve` is unchanged,
   so `leafpeek run` and `examples/web_page.py` are unchanged.
   - Tests are in `tests/test_web_page.py`: criteria 1, 4, 7 and 9. `REFUSED_NAMES` and `MIXED` are run from a loopback
     peer and from the listed peer.
   - `tests/test_browser_check.py` has a test that browser-check, which has no list, closes a network peer for GET,
     POST, HEAD and OPTIONS.
3. **Why reading fails, in `leafpeek/tools/browser_share.py`.**
   - `Answered(OSError)` is new.
   - `why` gives D9's lines.
   - `SharedInput` takes `tell` and has `retry`. `_follow` tells a line once for each new reason, and once more when the
     share answers again. Calling `tell` is guarded, so an error in it never ends the thread.
   - The tests use a stand-in for `latest`. It sets its event on the call after its list runs out, then blocks until the
     input is closed. A real `RemoteDisconnected` is produced by a bare socket server that reads the question and closes.
4. **`browser-app --network`, in `leafpeek/tools/browser_app.py`.**
   - The option uses `nargs="*"` and `action="extend"`.
   - `_run` builds the list before anything is bound.
   - The module function `tell` writes each line in one `write`, then flushes.
   - `host_for` takes `tell`.
5. **`browser-share --network`.** The option uses `nargs="+"` and `action="extend"`. `Share(..., peers=())` binds
   through `bound`.
   - A peer that is not this computer gets 403 for every path but `GET /latest`.
   - A POST is answered 403 before its body is read unless the peer is this computer, whatever `Host` and `Origin` say.
   - `_run` prints D7's line.
   - The tests cover criteria 1 to 6 and 9. Criterion 4 is checked with GET, POST, HEAD and OPTIONS. The tests that run
     `_run` to the end stop through `_StopsAtOnce`.
6. **Documents.** See "Records and documents changed" below. The rewritten QA plan is comment 20261218T015828Z. It
   replaces comment 20261218T013653Z: its scenario 3 now lists the lines browser-app really prints when the share is
   stopped and started again, as instruction 3 asked.
7. **Checks.** See "Test result" below.

No test binds `0.0.0.0`.
- The servers with a list are built with `quiet_server.EVERYWHERE` set to `127.0.0.1`. They are told the peer
  (`192.168.1.30`) and the address the connection arrived at (`192.168.1.20`) through `as_peer` in
  `tests/test_web_page.py`.
- Criterion 1's tests do not change `EVERYWHERE`.
- The bind test sets `HERE` to `192.0.2.1`, which this computer does not have. A server without a list then cannot be
  made, and one with a list can.
- No new test uses a fixed sleep.

## Test result

All run just now, in the worktree:

- **The whole suite**, `/Users/brian/Projects/LeafPeek/.venv/bin/pytest -q -p no:cacheprovider`: 4613 passed,
  112 skipped, in 845 seconds.
- **`leafpeek check-rules leafpeek/`**: "No forbidden names found.", exit code 0.
- **`tcw validate`**: 0 errors, 0 warnings, 0 unresolved.

By hand on this Mac, with real sockets, from the worktree:

- **`browser-share --network 192.168.1.30`** printed its usual two lines and then:

  ```text
  Also on the home network, with no password, for 192.168.1.30 only: any program on that computer can read the game's
  pictures. There, run: leafpeek browser-app --share 192.168.84.62:8772 --network. The share page still opens only at
  http://127.0.0.1:8772/ on this computer.
  ```

  - `lsof` showed it listening on `*:8772`.
  - `curl http://127.0.0.1:8772/` answered 200, and `/latest` with the reader header answered 204.
  - `curl` of `/latest` at this Mac's own network address (192.168.84.62, a peer that is not on the list) got no answer:
    status 000, curl exit 56, a reset.
  - It was stopped with SIGINT by its process id, and the port was free afterwards.
- **`browser-app --network 8.8.8.8`** printed one line on standard error and exited 1. So did `browser-app --network`
  with the default share ("127.0.0.1 is this computer"). Nothing was written to the data folder.

The full suite on Windows is left to the orchestrator (plan step 7).

## What the plan or spec got wrong

1. **`addresses` in `verify_request`** (plan step 1). It called `getsockname` in a place where an exception stops the
   server. It became two methods, `peer` and `arrived_at`, and `verify_request` now catches everything (instruction 1).
   The plan is corrected.
2. **The repeated option** (spec D3). Plain `nargs` silently kept only the last `--network`, so both commands now use
   `action="extend"` (instruction 4). The spec and plan are corrected.
3. **D9's "closed" line** (spec D9) wrongly said that a share that was only stopped "does not let this computer in". It
   was reworded (instruction 2).
   - The "nothing answers" line names `--network` only when the share is on another computer.
   - The timeout is printed in whole seconds.
   - Beyond the instruction, the "closed" line likewise drops its `--network` cause when the share is on this computer,
     since a loopback reader is always let in. It then says only "it was stopped."
   - The spec now gives both forms of each line, and the order of lines seen across a restart.
4. **The address-not-found wording.** Spec D7 said only that the "not found" text goes "in its place", but in both lines
   the address sits inside a URL or a command. The wording chosen is now in the spec:
   - browser-share: "There, run: leafpeek browser-app --share ADDRESS:8772 --network, with this computer's network
     address (not found: see docs/displays.md) as ADDRESS."
   - browser-app: "at this computer's network address (not found: see docs/displays.md) on port 8770,".
5. **An empty list with no share** (`network_list([], ...)`). The plan did not cover it, and argparse prevents it for
   both commands. It now raises a one-line `ValueError` all the same. `localhost` in `--share` is taken as this computer
   (optional instruction 10).
6. **The test helper `closed_without_answer`** (`tests/test_web_page.py`) did not expect a server that closes a
   connection as soon as it accepts it. Its `sendall` could then meet the reset and raise.
   - It now counts a refused send (`BrokenPipeError`, or a reset or abort) as closed too.
   - The existing tests that use it are unchanged, and pass.

Nothing else in the plan was disproved. The plan's own "Verification the tests cannot do" still stands:
- firewalls, the network profile and macOS's Local Network permission;
- which error a real refusal gives;
- how Chrome shows a closed connection.

## Records and documents changed

- **Capabilities.**
  - New: `tools/browser-share/home-network`, Partial. Its gaps say it is untested on a real home network, that there is
    no password, that only the computers named may connect, that only IPv4 number addresses are taken, and that the
    share page opens only on the game's computer. Its subjects are `frame-streaming` and `web-app`.
  - Changed: `tools/browser-share`. Its gaps now say "this computer, or with --network the computers the user names on
    the home network". Its description now says that browser-app says why it cannot read the share.
  - No taxonomy change.
- **`docs/displays.md`** ([Public-Display-API]). In "Sharing the game once…", "everything stays on this computer" now
  says "unless `--network` is given", and there is a list of the reasons browser-app gives. A new part, "From another
  computer on the home network", has everything criterion 11 lists.
- **`docs/compatibility.md`** ([Compatibility]).
  - The browser section says the readers may run on another computer with `--network`.
  - A row in the Browsers table's own columns (instruction 9): "Chrome | Windows, read from a Mac on the home network
    (`--network`) | Untested". Its evidence is the new capability record.
- **`docs/design.md`** ([Design-Decision]). "Sending pictures and results elsewhere" says how `--network` keeps "only to
  addresses that the user … has configured". Section 19 has a dated entry for plan review round 1.
- **The release note**, `docs/release-notes/upcoming/2026-12-17-opt-in-home-network-…-shared-on-one.md`
  ([User-Visible]): the two options, under New, and browser-app's reasons, under Changed.
- **Evaluated, with no change:**
  - `examples/web_page.py`: `serve` keeps its arguments.
  - `README.md`: its "The others" names these commands without options, and points to `docs/displays.md`.
  - `docs/plugins.md`, `CONTRIBUTING.md`, `AGENTS.md`, `docs/recordings.md`, `docs/game-data.md` and `docs/items.md`:
    their triggers do not fire.
- **Spec and plan:** corrected as listed under "What the plan or spec got wrong". The item's stage was not moved.
