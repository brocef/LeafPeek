# Implement round 4

Branch `faster-share`, worktree `.claude/worktrees/faster-share`, written on the Mac on 2026-12-21, unattended. This round
fixes the failure in the PC's clean reruns of round 3: a reader's connection to the share that was never made. No change
under `leafpeek/platform/`, and no dependency.

It answers no rejection: there is none yet.

## What the PC saw

Five clean runs of the page check at 92ff1156 (four with the 150 ms reader, one with `--reader-ms 400`):

- Four runs passed 33 of 33. Run 2 failed 2 checks: "worker, hidden" (criterion 12) and "MOST_PER_SECOND 10".
- Both failures had one shape. The reader's record line said "answered +4 s later with a failure; its connection was not
  made (TimeoutError: timed out)". The share had no line for that question.
- So the system did not connect the reader to the share on 127.0.0.1 within the reader's whole limit of 4 s. Each question
  opens a new connection, from a new port, 4 to 6 a second. Two other questions took about 15 ms to connect.

## The cause, as far as it can be known

The connection itself, on Windows, before the share's program sees it. Round 3's record rules out the share: a question the
share's server accepted would show "accepted", and the share's serving thread went on accepting the page's POSTs meanwhile.

What in Windows holds a connection back cannot be told from Python. Two candidates:

- **A port still in TIME_WAIT.** The share usually closes each answered connection first, so the share's side keeps each one
  in TIME_WAIT (a closed connection the system remembers for a while; on Windows up to 2 minutes by default). At about 10 connections a second that is about a thousand at any
  moment. If the reader's new connection comes from a port whose earlier connection is still in that state, Windows may not
  answer its first packet, and the reader's system sends it again only after a second or more. **This is the likelier one**:
  it fits "rare", "never made" and "a new port works".
- **A full queue of waiting connections** (`request_queue_size`, 5 in `socketserver`). **Ruled out.** On Windows a connection
  that finds the queue full is refused (Microsoft's documentation of `listen`), which Python raises as
  `ConnectionRefusedError`, not a time-out; on a Mac it is reset (`quiet_server.served`). It is also implausible: about 10
  connections a second arrive, and the serving thread only checks the address and starts a thread for each. So the queue is
  left at 5.

Either way the cure is the same: give up a connection that is not made quickly, and make a new one from another port.

## The fix: option (b), a short first try to connect

`leafpeek/tools/browser_share.py`:

- `latest` now asks through `Connection`, a small subclass of `http.client.HTTPConnection`. Its `connect` makes **at most two
  tries**:
  - the first within `CONNECT_FIRST` = 0.5 s;
  - if that one was not made in time (`TimeoutError` only), a new connection within the rest of the question's limit.
- The two together never take longer than the limit given (4 s for `SharedInput`). Once connected, each read and write of the
  answer has the whole limit, as before, since the share may wait `WAIT` (2 s) before it answers.
- Any other error (refused, reset, name not found, no route) is raised at once, as before. A limit of 0.5 s or less (as
  `browser-check --shared` can give near its end) is one try, as before.

`latest` is the real reader's path: `SharedInput` (and so `browser-app`), `browser-check --shared` and
`tools/measure_picture_rate.py` all use it.

**Why 0.5 s.** A healthy connection takes one trip there and back: under a millisecond on one computer, and on the home
network 9 ms at the 90th percentile and 74 ms at most (the pings of W4 and W5). Half a second is over six times the worst trip
seen, so it cuts no healthy connection off; one cut off anyway is only tried again, not lost. A stall now costs half a second
instead of 4. That stays well inside `UNTAKEN` (1 s), so the picture waiting at the share is still taken.

**Why only two tries, the second with the rest.** Windows can take more than a second to refuse a connection to a port nothing
listens on (`quiet_server.served` says so). With short tries only, a stopped share on Windows would be told as "no answer in
4 seconds". With the rest of the limit, the second try sees the refusal.

**What the failure lines say now.** Unchanged:

- a share not running: "nothing answers on that port. Is leafpeek browser-share running?" (on a Mac at once; on Windows after
  the first try and the refusal);
- a wrong address or a firewall: "no answer in 4 seconds. …". Both tries together take 4 s, so the line stays true;
- refusals, resets, 403, names and routes: raised at once, the same lines as before.

**Why not the other options.**

- (c) The queue: ruled out above, so not changed (it also sits in `leafpeek/host/quiet_server.py`, shared with the other
  servers).
- (a) One kept-open connection per reader (HTTP keep-alive): it would avoid connecting at all, but it changes the protocol:
  the share's handler, idle connections held by the share's threads, and a connection gone stale when the share is started
  again. (b) covers the stall on one computer and on the home network alike, so (a) was not needed.

## The page check uses the same path

`tools/check_share_page.py`:

- Its reader already asked through `browser_share.latest`. `Traced`, which records how each question's connection went, is
  now a subclass of `browser_share.Connection` and is put in its place while the check runs. So the check connects through
  the product's own two tries.
- A reader line now also says when a question's first try was given up ("its first try to connect was given up +N and a new
  one made").
- Such questions lose no picture, so they would not show in the record of untaken pictures. Each case with a reader now
  counts them (`connects_tried_again` in its printout), and prints a `record: reader: … first try to connect given up …` line
  for each (up to 5 a case). So the PC's reruns show whether the stall still happens, and how long the recovered question took.
- Every limit in the check is unchanged.

## Tests

New, in `tests/test_browser_share.py`. A stand-in for the system's connect (`socket.create_connection`, which `http.client`
uses) records each try's limit. It can make a try "stall": it waits out the limit the code gives it (waiting on an `Event`
nobody sets) and then fails as the system would. Or it can make a try refuse slowly, as Windows does. No fixed sleep.

- `test_a_connection_that_is_not_made_is_tried_again_at_once`: the first try stalls. The real share answers the second, picture
  1 is taken, the first try's limit is `CONNECT_FIRST` (at most 0.5 s), and the answer comes within 0.9 s. **Fails without the
  fix**, with the PC's error: `TimeoutError: timed out` after 4 s.
- `test_the_wait_for_a_newer_picture_keeps_its_whole_limit`: a question whose share waits longer than `CONNECT_FIRST` is
  answered with 204, not cut off; one try.
- `test_a_share_that_never_connects_fails_after_the_whole_limit_and_says_so`: both tries stall. There are two, the first
  `CONNECT_FIRST`, the second the rest, and `why` tells "no answer in 4 seconds".
- `test_a_refusal_slower_than_the_first_try_is_still_told_as_a_refusal`: Windows' slow refusal. The second try sees it, and
  `why` tells "nothing answers on that port".
- `test_a_refused_connection_is_told_at_once`: a free port is refused, through the system's own connect; on a Mac in one try.

Seen failing without the fix: the first four (the first by its `TimeoutError`, the others since `CONNECT_FIRST` is missing);
the last passes either way (it guards the "at once" behaviour).

```
.venv/bin/pytest -q -n 0 tests/test_browser_share.py -k <the five>   ->  4 failed, 1 passed without the fix
.venv/bin/pytest -q tests/test_browser_share.py tests/test_browser_check.py tests/test_no_fixed_sleeps.py  ->  226 passed in 3.51s
python -m leafpeek check-rules leafpeek/                             ->  No forbidden names found. (exit 0)
git diff --stat origin/main...HEAD -- leafpeek/platform pyproject.toml package.json web/library/package.json  ->  prints nothing
```

On the Mac (quiet), once, at low priority, through the new connect path:

```
tools/check_share_page.py   ->  33 of 33 passed, exit 0; "All checks passed."; no record lines;
                                connects_tried_again 0 in all 13 cases with a reader;
                                sharing again 3.75 pictures a second
```

The Mac has never shown the stall, so this run shows only that the check still runs and passes through `Connection`; the
fix itself is shown by the first test above, and on the PC by the reruns below.

## Design, spec and compatibility

- `docs/design.md`, section 19: a dated paragraph, "A reader's connection to the browser share (2026-12-21)", with the two
  tries, the reasons for 0.5 s and two tries, and why keep-alive was not taken.
- The spec says nothing about how a reader connects, and no criterion changes: unchanged.
- `docs/displays.md`'s reasons (including "no answer in 4 seconds") stay true: unchanged.
- `docs/compatibility.md`: nothing LeafPeek works with changes: unchanged.

## For the Windows session

On this branch at the round's commit or later, nothing else running (as for round 3's clean reruns). Before the first run:
`Get-Counter '\Processor(_Total)\% Processor Time' -SampleInterval 2 -MaxSamples 3`, and the top ten programs by processor time.

```powershell
.venv\Scripts\python -m pytest -q tests\test_browser_share.py -k "tried_again or whole_limit or never_connects or slower_than_the_first or told_at_once"
.venv\Scripts\python tools\check_share_page.py
.venv\Scripts\python tools\check_share_page.py
.venv\Scripts\python tools\check_share_page.py
.venv\Scripts\python tools\check_share_page.py
.venv\Scripts\python tools\check_share_page.py --reader-ms 400
```

Send back:

- the pytest line: the five tests pass on Windows too (the refusal test there may take two tries; it allows that);
- each run's full printout, every `record:` line whole, and each case's `connects_tried_again`.

What decides it:

- 33 of 33 in all five runs: done. Any `record: reader: … first try to connect given up …` lines show the stall still happens
  and is now recovered from. How long those questions took tells whether 0.5 s is the right first limit.
- A failure whose reader line says "its first try to connect was given up … ; its connection was not made": the second try
  stalled too. Then the next step is (a), one kept-open connection.

## Still open

- The cause on Windows is not proven; the fix does not depend on which candidate it is.
- W6 (`tasks/faster-share-eight.yaml`) has not arrived; it does not hold up review.
