# Implement round 3

Branch `faster-share`, worktree `.claude/worktrees/faster-share`, written on the Mac on 2026-12-21, unattended. This round
looks into the one failure in the clean PC reruns of round 2: "sharing again on the same page" (R1 failed, R2 passed with
pictures lost the same way). No change under `leafpeek/platform/`, no dependency, and no product code changed.

It answers no rejection: there is none yet.

## What the PC saw

From the Windows session's records (R1 and R2, branch at 6b661beb, no other game open):

- R2: the reader asked "after 32" at +865 ms. Picture 33 arrived at +959 and was not given to it; its POST was held 1 s and
  answered untaken. Pictures 34 and 35 went the same way. The reader's question ended at +4875 with a failure.
- R1: the reader asked "after 27" at -378 and failed at +3628. Pictures 29 to 31 were held 1 s each and lost. The reader's next
  question, at +4136, came to the share at +4136 and was given 32 at once.
- In both runs the share has **no line at all** for the question that failed.

## The cause, as far as the code can tell it

**The question was not tied to the old sharing, and the share's wake-up did not miss it.** It never reached the share's waiting
point (`Share.after`, `leafpeek/tools/browser_share.py:170`).

- **The share has no state of a sharing of its own.** It only sees pictures arrive: `Share.put` (`browser_share.py:161-168`)
  numbers each one on from the last (`self.arrived += 1`, `:165`) and wakes every waiting question (`notify_all`, `:167`).
  Stopping and sharing again on the page changes nothing in the share: same `Share`, same `_changed`, numbers going on. Only
  `Share.stop` (`:209`), when the whole share ends, marks anything.
- **The questions that failed were not asked across a stop.** The check measures "sharing again" only after `shared()` has seen 6
  pictures of the new sharing arrive (`tools/check_share_page.py`, `shared` and the case after "Stop"). In R2 the reader had
  already taken 29 to 32 of the new sharing when it asked "after 32"; in R1 it had taken 27.
- **The failures last exactly the reader's time limit**: 4.010 s (R2) and 4.006 s (R1). `latest` waits `WAIT + 2` = 4 s
  (`browser_share.py:262`), while `Share.after` answers within `WAIT` (2 s, `:39`), with a picture or with 204. A question
  that reaches `after` cannot go unanswered for 4 s.
- **The check records a question when `after` returns** (`Watched.watched_after`). A question that entered `after` at +865
  would have returned by +2865 and been recorded; the record was printed after +4875. So the question never entered `after`.

So the question stopped somewhere between the reader's `connect` and the share's `do_GET` (`browser_share.py:96`): the
system's connection, the server's serving thread accepting it (`socketserver`'s `serve_forever`, `quiet_server.QuietServer`),
or the thread that answers it reading the request. The record could not tell which: it did not log those steps. The page's
POSTs went on arriving during both stalls, so the serving thread was not stopped for every connection, unless those POSTs came on
connections Chrome had opened earlier. On the Mac none of this has ever happened (five quiet runs and three loaded ones in
rounds 2 and 3).

The task's two likely causes are both ruled out by the test below: a question waiting while the page stops and shares again,
including a stop longer than `FRESH`, is answered by the new sharing's first picture at once, and that picture's POST is
answered as taken.

## The fix

**No product change.** There is no fault in the share to fix: the code path a reader's question takes is the same in every case,
and the test below shows it works across a stop and a new sharing. Changing the product (for example a shorter connect time
limit in `latest`) would guess at a cause not yet known, and would change the D9 reasons `why` tells.

**The check now says where a question stopped** (commit 6243b6e0, `tools/check_share_page.py`):

- `Traced` takes the place of `http.client.HTTPConnection` while the check runs, and tells the reader's thread only when its
  connection was made and from which port. Nothing else about the connection changes.
- `Watched` records each connection the share's server accepted (its `get_request`) and each GET its handler began (its
  `do_GET`), with the port it came from. Each question is now recorded when it comes, so one still waiting shows as "not
  answered yet".
- Each reader line of the record now ends with how its question got in, for example `connected +865 from port 51234, the share
  accepted it +865, read its GET never by now (TimeoutError: timed out; meanwhile the share accepted 3 other connections)`, or
  `its connection was not made (...)`. The docstring of `record` says how to read each.
- Seen working on the Mac with a scratch script (not committed) that held the share's serving thread in `verify_request`: the
  question failed after 4.0 s, the share had no question line, and the reader's line said "accepted it +0, read its GET never by
  now (TimeoutError: timed out; meanwhile the share accepted 0 other connections)". That is the PC's pattern.

**"Sharing again on the same page" is tightened**: it also asks `taken_a_second > 0`, as the Windows session suggested. Every
other limit is unchanged.

## Tests

- New: `test_a_question_waiting_while_the_page_shares_again_takes_the_new_sharing_s_first_picture` in
  `tests/test_browser_share.py`, twice ("a short stop", "a stop longer than FRESH"), with the real 1 s hold. The old sharing's
  last picture is taken; a question "after 1" waits; the new sharing's first picture is posted. It asserts the question gets
  picture 2 and the POST is answered, each within half of `UNTAKEN`.
- It passes on the branch as it is, since there is no product fault. To show it can fail, it was run with the `notify_all` in
  `Share.put` taken out (then put back with `git checkout`): both cases failed, the question timing out. That is the "the share
  sees it and the wake-up misses it" case the task asked about.

```
.venv/bin/pytest -q -n 0 tests/test_browser_share.py -k shares_again     ->  2 passed (2 failed without put's notify_all)
.venv/bin/pytest -q tests/test_no_fixed_sleeps.py tests/test_browser_share.py   ->  182 passed in 3.56s
python -m leafpeek check-rules leafpeek/                                  ->  No forbidden names found. (exit 0)
tools/check_share_page.py on the Mac (quiet)                              ->  33 of 33 passed, exit 0, no record lines;
                                                                              sharing again 3.75 a second, taken 3.75, untaken 0.0
git diff --stat origin/main...HEAD -- leafpeek/platform pyproject.toml package.json web/library/package.json  ->  prints nothing
```

## Design and spec

Unchanged: the product's behaviour and the spec's criteria are as they were. The check's tighter case and its record are the
check's own.

## For the Windows session

On this branch at 6243b6e0 or later, nothing else running (as for round 2's clean reruns), each run with
`Get-Counter '\Processor(_Total)\% Processor Time' -SampleInterval 2 -MaxSamples 3` before it:

- four runs of `.venv\Scripts\python tools\check_share_page.py`, then one of `.venv\Scripts\python tools\check_share_page.py
  --reader-ms 400`;
- send back each run's full printout, every `record:` line whole (the reader lines are longer now), and the top ten programs by
  processor time before the first run.

What the reader lines will decide:

- "its connection was not made": the system on the PC did not connect the reader in 4 s. Then the next round looks at the
  connection itself (for example a shorter connect time limit and asking again at once, in `latest` and so in `SharedInput`).
- "accepted it never by now" or a late "accepted": the share's serving thread was held up.
- accepted in time but "read its GET" late or never: the thread that answers the question started or read late.
- If the stall shows again only in the check's own program (the reader and the share in one Python), and the product on the
  PC loses nothing in real use (as in W5), the fix may belong to the check rather than to the product.

## Still open

- The cause on the PC, from the reruns above.
- W6 (`tasks/faster-share-eight.yaml`) has not arrived; it does not hold up review.
