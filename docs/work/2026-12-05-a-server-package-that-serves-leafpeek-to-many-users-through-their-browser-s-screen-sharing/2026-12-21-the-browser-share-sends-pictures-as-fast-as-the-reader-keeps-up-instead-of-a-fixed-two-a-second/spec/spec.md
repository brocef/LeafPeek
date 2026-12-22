# Spec: the browser share sends the next picture when a reader has taken the last one

Written on the Mac, branch `faster-share`, 2026-12-21, unattended; revised after review round 1 (summary near the end).
Open questions were decided here; each is marked **Assumption** and listed under "For the owner to confirm".

## Capability changes

- **Changed: `tools/browser-share`.** The page sends a new picture each time a reader has taken the last one, up to 4 a
  second by default, instead of one every half second. With nobody reading it sends about one a second. Its Gaps lose
  "about two pictures a second" and gain the measured rate at home.
- **Changed: `helpers/gain-messages` and `plugins/progression-tracker`.** Their "The share sends about two pictures a
  second" becomes the measured rate and what it was measured to tell.
- No new capability and no taxonomy change: this is the same share, at another pace (`leafpeek.taxonomy/frame-streaming`).

## Problem

The pace is fixed by the page, whatever the rest of the chain could take:

- The worker starts a new picture at most every `PACE_MS = 500` ms (`leafpeek/tools/browser_share.html:20`, `:70`), and the
  page-thread fallback waits the same (`:277`). The page text promises "About two pictures a second" (`:15`).
- The share answers each `POST /picture` at once with 204 (`leafpeek/tools/browser_share.py:133-134`) and keeps only the
  newest (`:140-147`). It never learns whether anyone read a picture, so it cannot tell the page to hurry or wait.
- A reader asks `GET /latest?after=N` and waits up to 2 s for a newer one (`browser_share.py:149-160`). `SharedInput`
  (`browser_share.py:282-334`) asks again as soon as it has unpacked a picture and handed it on with `submit` (`:325`),
  whether or not the engine took it; the engine reads the newest of those (`most_waiting=1`, `browser_share.py:250`;
  `leafpeek/engine/inputs.py:199-204`).

So at home LeafPeek reads two pictures a second where the network and the Mac could take more, and while nobody reads the
page still makes two a second. Figures from the completed picture-rate item
(`.../2026-12-18-the-browser-share-sends-pictures-often-enough-that-a-gain-message-is-not-missed-between-two-of-them/spec/spec.md`):

| Step, one whole 2560 × 1440 picture | Time |
|---|---|
| Drawing and PNG in the page's worker | 110 to 138 ms (99 ms headless, idle) |
| Size | 3.8 to 6.8 MB (4.7 and 5.4 MB on average on two kept shares, server spec fact 1) |
| Over the owner's home network, about 40 MB a second | about 120 to 170 ms |
| Unpacking on the Mac, then the engine's step | 31 ms, then 62 ms (inventory open) |

**Expected:** the page encodes the next picture while the last one crosses the network, so the slowest step sets the pace:
the network, at about 5 to 7 pictures a second on the Mac, above the default ceiling of 4 (D2).

**More than one reader** can read one share today: the server is threaded (`leafpeek/host/quiet_server.py:129`) and nothing
counts readers. The share's own terminal line also asks for the newest picture (`browser_share.py:384`), and so do
`tools/measure_picture_rate.py:54` and `leafpeek/tools/browser_check.py:214`.

**Sweep for other fixed paces** (repository-wide, `grep` for `setTimeout`, `PACE`, `sleep(1`):
`browser_check.html:129` (the one-off check's own page, one a second: a non-goal); native capture at `inputs.RATE = 4`
(`inputs.py:21`; out of scope in the request); `browser_share.py:383` and `browser_check.py:220` (a once-a-second printout
and a retry after a restart, which set no pace). The server spec's 500 ms is below ("What the server spec should change").

## Goals

1. The page makes a new picture when a reader has taken the last one, so the pace follows the slowest of the page, the
   network and the reader, up to a ceiling.
2. The time for the "ready" signal to travel back from the reader is hidden: the page makes picture n+1 while picture n
   crosses the network and is read.
3. At most one picture is in each of three places: being read by the engine; with `SharedInput` (crossing the network,
   being unpacked, or waiting for the engine); and at the page or share (being made, or sent and unanswered). Nothing
   older piles up anywhere.
4. The rate, the delay behind the game, the processor time on the player's PC and the network load are measured, and the
   ceiling is set from them (the rule in D9).

## Non-goals

- Sending only the parts that changed, or only some areas (design "Sending less"; server parts 6a, 6b).
- The server's share page (server part 4): this spec only says what that part should take from here.
- Native capture's default rate, the engine's speed, and `leafpeek browser-check`'s own page (one picture a second).
- Sending a picture to two readers at their own paces: the fastest reader sets the pace (D5).
- Pictures over the internet from the home share: whole pictures are too large (server spec, fact 1).
- A default above 4 a second. M4 measures whether it would help; raising it is a later decision recorded in the item.

## Design

**D1. The share answers a picture's POST when a reader takes it.** Under the share's lock (`_changed`), the share keeps
`taken`: the highest picture number it has given to a taking request (D3). It only grows. It is set to the number of the
tuple actually given, in the same locked step that chooses that tuple and checks it is fresh (`FRESH`, 5 s, as now). An
answer of 204 (nothing fresh) sets nothing. The share's HTTP writes happen after the lock is let go.

The POST of picture n is held until one of these, checked under the same lock:
- `taken >= n`. A take that happened before the POST began to wait counts. A take of n-1 chosen before n arrived never
  releases n;
- `UNTAKEN` (1 s) has passed since n arrived, so that with nobody reading the share still gets a fresh picture about once
  a second, and a reader that comes is given one at once;
- the share stops: `Share.stop` sets a stopping mark under the lock and wakes every waiter before it shuts the server.

The answer stays 204 and gains the header `X-Holds: taken`, which tells the page this share holds answers (D2). The page
already starts nothing before that answer (`browser_share.html:100-113`, and `:266-271` in the fallback), so no new message
is needed. A page loaded before this change (a tab left open) waits for the held answer and then its own 500 ms, so it
sends two a second or fewer.

**D2. The page makes the next picture as soon as a holding share answers.**
- `PACE_MS` goes. `MOST_PER_SECOND = 4` (the one place in the page) keeps starts at least 250 ms apart. 4 is the rate every
  recording and helper was tuned at (Risks). M4 decides whether a later item may raise it.
- The page's address can lower it, `http://127.0.0.1:8772/?most=2` (a whole number from 1 to 4; anything else is ignored).
  This allows the A/B measurement below, and gives a player whose computer struggles a way out.
- **An answer without `X-Holds: taken`** comes from a share started before this change. Such a share serves the new page
  (it reads it from disk at each request, `browser_share.py:90`) but answers at once. The next start then waits until
  500 ms after the last began, as today, so the new page never sends back to back.
- On the answer, the worker takes the newest frame Chrome gave, as now (`:43-55`). If Chrome gave none since the last
  picture, it waits for one until `AGAIN_MS` has passed, then sends the last again with `again`, as now. **`AGAIN_MS` now
  counts from the start of the last send, not from its answer** (today `:112` sets it after the answer). Otherwise a held
  answer of 1 s plus 1 s more would send a still window only every 2 s.
- The page-thread fallback follows the same answers, the same ceiling and the same `AGAIN_MS` rule (its frame wait at
  `:203` is shortened by the time since the last send began).

So one picture is made ahead: the page makes n+1 while n is on its way to the reader and being read.

**D3. Readers take; watchers do not.** A question `GET /latest?after=N&watch=1` is given pictures as any reader is, but
sets no `taken`. `Share.after` gains `take` (default true); with it false, nothing is recorded. These watch:
- the share's own freshness check (`browser_share.py:384`, which calls `Share.after` directly with `take=False`);
- `tools/measure_picture_rate.py`, unless it is told `--take`;
- `leafpeek browser-check --shared` (**assumption**, A7): it is a short check that reads values, not a rate. If it took,
  a check run on the player's PC, where a reader is fast, would raise the pace and the PC's load for everyone.

Only `SharedInput` takes. `latest()` (`browser_share.py:215-233`) gains `watch: bool = False`, which adds `&watch=1`, and
puts the answer's `X-Held-Ms` and `X-Waited-Ms` into the `about` it returns (as `held_ms`, `waited_ms`), so that its
callers keep their shape. A share from before this change ignores `watch` and sends neither header.

**D4. `SharedInput` asks for the next picture once the engine has taken the last one it handed on.**
- `submit_numbered` hands a picture over as `submit` does, and returns the number it queued, or None when it kept nothing; a bad
  picture still raises. (Changed in the merge of main on 2026-12-22: here `submit` itself returned the number. On main it had come
  to return the pixels it took, which `leafpeek host-process` hands over again for `R`, and `docs/displays.md` tells other programs so.)
- `PushInput` gains `used`: the number of the last picture `next` took from the queue, set in `next` under the lock, with
  a notification. It also gains `close()`, which marks it closed and wakes every waiter; `open` clears the mark.
- After a `submit_numbered` that returned n, `SharedInput` waits, without polling, until `used >= n`, the input is closed, or `LOST`
  (3 s) has passed (a safety net; it then asks again, as today). It never waits after one that returned None or
  raised. `SharedInput.close` (called by `Engine.stop`, `leafpeek/engine/loop.py:139-141`) also closes its `PushInput`,
  so the wait ends when the engine stops, and so does the follower after its current question.
- `PushInput`'s other users (`leafpeek/host/process.py:287`) never wait, so they behave as before.
A fast engine takes each picture at once, and nothing changes. A slow one is never sent pictures it would only drop; the
share then answers the page later, so the page makes fewer. This gives Goal 3's bound: the engine reads n; `SharedInput`
holds n+1 (asked for once n was taken); the page or share holds n+2 (made once n+1 was given). n+2 is usually made before
the reader asks for it, so the question's trip back costs nothing.

**D5. With several taking readers, the first to take a picture answers the page.** The pace is the fastest reader's; the
others are given the newest picture when they ask, as now. Watchers never raise the pace.

**D6. What each picture tells, for the delay.**
- In `X-About`, joining `ABOUT` (`:41`): `made_ms`, from Chrome giving the frame to the start of its POST (the page);
  `upload_ms`, from the POST's request line to the end of its body (the share, `browser_share.py:125`). `send_ms` now
  includes the hold.
- The answer to `GET /latest` adds `X-Held-Ms` (from the picture's arrival to this answer) and `X-Waited-Ms` (how long this
  question waited for it), as whole numbers. `SharedInput` keeps, for each picture: the trip (the question's time less
  `X-Waited-Ms`), unpacking, and the wait until the engine took it.
- With `LEAFPEEK_DEVELOPMENT=1`, `browser-app` prints a line once a minute: pictures taken a second, and the median and
  90th percentile of the age and of each of its parts.

**The delay behind the game, in plain numbers.**
- **Age**: from Chrome giving the frame to the engine starting to read it. It is `made_ms` + `upload_ms` + `X-Held-Ms` +
  the trip + unpacking + the wait for the engine.
- **Half the gap**: something the game draws waits on average half the time between two pictures before a picture shows
  it. At 2 a second that is 250 ms; at 4 a second, 125 ms.
- **Delay** = age + half the gap. Chrome's own capture step is the same for both schemes and is left out.
- Today at home: age about 310 ms (130 made, about 10 upload on the same PC, 0 held, 150 trip, 31 unpacking), plus 250:
  about 560 ms. At 4 a second: age about 360 ms (the picture made ahead waits about 50 ms at the share or for the engine),
  plus 125: about 485 ms, so about 75 ms less. The delay rule in D9 alone is therefore not expected to keep 4.

**D7. The share's 10-second line** (`browser_share.py:389-391`) also says how many pictures readers took a second, and how
many megabytes a second it gave them. This is the network load, measured where it is sent.

**D8. Texts.** The page says "As many pictures a second as LeafPeek reads, up to 4, are sent, to this computer only."
(`:15`). The page's own count, "about N a second" (`:145-155`), stays; it already says the rate the request asked for.
Documents: `docs/displays.md:229-235`, design 5.5 "A browser's pace" (`docs/design.md:536-544`) and `:1536`,
`docs/compatibility.md:210`, the three capabilities, and a release note under "Changed" in `docs/release-notes/upcoming`.

**D9. The ceiling is set from measurement.** `MOST_PER_SECOND` stays 4 only if both rules hold; otherwise it becomes 2,
today's rate. D1 to D8 stay in every case: they never send more than today at the same ceiling, and half while nobody reads.
- **It helps** (**assumption**, A3), either of:
  - M1 shows 4 a second telling more than 2 on at least one of its measures (gain messages told, shop rows, descriptions,
    seconds to the map name), and worse on none; and the Mac reads more than 2.5 a second in W5;
  - the median delay in W5 is at least 100 ms lower than in W4 (not expected, D6).
- **It costs what the owner accepts** (**assumption**, A2), W5 against W4:
  - Chrome and the share's Python use at most one core more (`\Process(chrome*)` plus `\Process(python*)`: at most 100
    higher), and the whole PC (`\Processor(_Total)`, 100 meaning every core) at most 15 points more;
  - the ping to the Mac: 90th percentile under 20 ms and the most under 100 ms; and the owner sees no stutter.
  If the cost is too high at 4, the ceiling becomes 3 if 3 meets it, else 2.

### How it is measured

**M1. Offline, on the Mac (the orchestrator; recordings read only, nothing written).** A new
`tools/measure_fewer_pictures.py RECORDING...` reads native recordings in `~/LeafPeekData/recordings` through the engine. It
reads every picture, one in 2 and one in 4 (each start averaged), and prints for each:
- gain messages told against the status bar's EXP rise, and any told twice (`gains-2560`, `gains-bright`, `gains-bright-2`,
  `gameplay-2026-12-03`);
- seconds from a map change to the new map name (`map-change-1` to `-4`);
- distinct shop rows read, and item descriptions read, while the pointer moves over a shop (`sweatbottom-shop`,
  `own-shop-open`, `auto-session-20261204-105026`).

Pictures are made browser-like (`tests/chrome_like.py`) where the readers read a browser's pictures at that interface size,
and read as they are otherwise. All these recordings are 4 a second (every frame 0.25 s apart), so this compares 4, 2 and 1.

**M2. Heavy, on the Windows PC, game closed** (W1, W2): `tools/check_share_page.py` gains the criteria below and prints,
for each case, the processor time a second of every process whose command line holds its Chrome's profile folder.
**M3. Light, while the owner plays** (W4, W5): Windows counters, the share's line, and on the Mac the line from D6.

**M4. Always: a native recording at 8 a second, by the owner** (W6). Implement adds a collection task,
`tasks/faster-share-eight.yaml` (kind `recording`, platform `any`, amount 1, 180 s): kill monsters for a minute, open a
shop and move the pointer over its rows, then change map once. The Development plugin records the engine's own pictures
(`leafpeek/frames/clips.py:182`), and `leafpeek run` captures at `RATE = 4` with no option (`leafpeek/tools/run.py:116`). So
implement adds `leafpeek run --rate N` (1 to 10, default 4, as `leafpeek record --rate`), and the task's text asks the owner
to start with `--rate 8` (**assumption**, A8). M1 then reads it at 8, 4 and 2. It passes when at 8 no gain message, item or
meso is told twice, and the result is written in the item. It does not hold up review: the default stays 4 either way.

### Steps for the Windows session

On the branch `faster-share`, from the top folder, in PowerShell, once implement has finished. Report every printout in full.

- **W1, W2** (game closed): `.venv\Scripts\python tools\check_share_page.py`, then the same with `--reader-ms 400`.
- **W3** (game open; the owner says when): start `.venv\Scripts\leafpeek browser-share --network MAC_ADDRESS`. Open
  `http://127.0.0.1:8772/?most=2` in the owner's Chrome and share the game's window (other tabs idle). The orchestrator
  starts `LEAFPEEK_DEVELOPMENT=1 .venv/bin/leafpeek browser-app --share PC_ADDRESS:8772 --network` on the Mac.
- **W4** (owner playing, for 2 minutes). In a second PowerShell, at normal priority, run the counters and the ping together:

  ```powershell
  $p = Start-Job { ping -n 120 MAC_ADDRESS | Select-String 'time[=<](\d+)ms' | ForEach-Object { [int]$_.Matches[0].Groups[1].Value } }
  $s = Get-Counter -Counter '\Processor(_Total)\% Processor Time','\Process(chrome*)\% Processor Time','\Process(python*)\% Processor Time','\Network Interface(*)\Bytes Sent/sec' -SampleInterval 2 -MaxSamples 60
  $s.CounterSamples | Group-Object { ($_.Path -replace '^\\\\[^\\]+','') -replace '\((\w+)#\d+\)','($1)' } | ForEach-Object { '{0}: {1:N1}' -f $_.Name, (($_.Group | Measure-Object CookedValue -Sum).Sum / 60) }
  $t = @(Receive-Job $p -Wait | Sort-Object); 'ping: {0} answers, median {1} ms, 90th percentile {2} ms, most {3} ms' -f $t.Count, $t[[int]($t.Count / 2)], $t[[int]($t.Count * 0.9)], $t[-1]
  ```

  Then copy the share's last 10-second lines and the share page's line. The orchestrator copies the Mac's minute lines.
- **W5**: reload the share page at `http://127.0.0.1:8772/` (no `most`), share the window again, and repeat W4. The owner
  says whether the game played as smoothly as in W4.
- **W6** (the owner, any time): the collection task of M4.

## Acceptance criteria

Tests in `tests/test_browser_share.py` and `tests/test_inputs.py`, through the real `Share` over HTTP and the real
`SharedInput`. None of them waits a fixed time; each waits on an event, with a time limit only to fail. The tests that POST
and expect an answer at once (the `post` helper, `tests/test_browser_share.py:73`, used for example at `:261`) set
`UNTAKEN` small or post from a thread.

1. A POST is not answered while no reader has taken its picture. It is answered once a reader is given that picture, or a
   later one (for example after `after=0` while a later picture arrived). Its 204 carries `X-Holds: taken`.
2. Races (C1): a take of n chosen before n+1 arrived leaves the POST of n+1 held; a take made before the POST of n began to
   wait answers it at once; a 204 to a reader (no fresh picture) answers no POST.
3. With nobody taking, a POST is answered once `UNTAKEN` has passed. The test sets `UNTAKEN` small, and checks that a long
   `UNTAKEN` keeps the answer back.
4. A question with `watch=1` is given the picture, and the POST stays unanswered. So does `Share.after(0, 0, take=False)`.
   `latest(..., watch=True)` sends `watch=1`, and `latest` returns `held_ms` and `waited_ms` from the headers.
5. With two taking readers, the first to be given a picture answers its POST. The second, asking later, is given the newest.
6. `Share.stop` returns, and the held POST gets an answer or a closed connection, within the test's limit (no thread
   remains, as `tests/conftest.py` checks).
7. `SharedInput` asks no further question while the engine has not taken the picture it handed on. It asks the next as soon
   as the engine takes it (the share's count of questions shows both). `SharedInput.close`, and `Engine.stop` through it,
   end that wait; a `submit` that kept nothing starts no wait.
8. Every other `PushInput` behaves as before (the existing tests in `tests/test_inputs.py` and `tests/test_engine.py` pass
   unchanged).
9. `X-About` keeps `made_ms` and `upload_ms`; a `GET /latest` answer carries `X-Held-Ms` and `X-Waited-Ms` as whole numbers.

In the separate headless Chrome with made video (`tools/check_share_page.py`; W1 and W2, reported by the implement round,
or by the Windows session if it cannot run on the Mac). Its checks of `const PACE_MS = 500;` (`:221-222`, `:336`) become
checks of `MOST_PER_SECOND`, which the check can change in the page it serves, as it changes `PACE_MS` today.

10. With a simulated reader that takes each picture and asks again 150 ms later: 3.6 to 4.05 pictures a second, in front,
    hidden and shown again (the picture-rate item's three states). With `MOST_PER_SECOND` set to 10 by the check: 4.5 or
    more, so the reader, not the ceiling, sets the pace.
11. With `--reader-ms 400`: 2.2 to 2.6 a second. With no reader: 0.8 to 1.2 a second, both with the window changing and
    with it still. With `?most=2` and the 150 ms reader: at most 2.05 a second.
12. Back-pressure, counted apart from the reader: in each case with a reader, the pictures arriving at the share a second
    exceed the pictures the reader took a second by at most 0.1. Starts and answers alternate: the page never has two
    pictures made and unanswered.
13. The median of `made_ms` + `upload_ms` + `X-Held-Ms` is under 300 ms with the 150 ms reader, and under 550 ms with
    `--reader-ms 400`.
14. Mixed versions (B3): the new page against a share that answers at once without `X-Holds` (a stand-in in the check)
    sends at most 2.05 a second. The page from `main` (`git show main:leafpeek/tools/browser_share.html`), served by the new
    share, sends at most 2.05 a second with the 150 ms reader and keeps sending with no reader.
15. Without `MediaStreamTrackProcessor`, the page-thread loop follows the same answers: criterion 11's "no reader" (both
    windows) and `?most=2` hold for it.

Measurement and documents:

16. M1's and W1 to W5's printouts are in the implement round, with the ceiling chosen by D9 and why. M4's task is in
    `tasks/` and `leafpeek run --rate` works; M4's printout is added to the item when the recording arrives.
17. The documents in D8 say the measured rate and the rule. These places, which say today that the share sends about two
    a second, say the new pace instead: `docs/displays.md:229`, `docs/design.md:536` and `:1536`, `docs/compatibility.md:210`,
    `browser_share.html:15`, and the Gaps of the three capabilities (browser-share line 10, progression-tracker line 12,
    gain-messages lines 53-54). `grep -rniE "about (two pictures|twice) a second"` over `docs/*.md`, `docs/capabilities`
    and `leafpeek` then prints nothing (today it prints the first seven).
18. The three capabilities in `capabilities.yaml` are changed as "Capability changes" says. `tcw validate` passes.

## Risks

- **Rules that count pictures change meaning above 4 a second.** `leafpeek/helpers/gains.py` judges fading per picture:
  `SHAKE` (0.02, `:17`), `LEAST` (0.15, `:25`), `LIKELY` (1.5, `:26`) and `HARDLY` (0.2, `:28`). At 8 a second a line fades
  half as much between two pictures, closer to `SHAKE`, so a message could be told twice. `leafpeek/engine/learning.py`
  `OFTEN = 3` (`:24`) and `TWICE = 2` (`:29`) count pictures in which an item or a name must look the same; at 8 a second
  they are met in half the time. Every recording and helper was tuned at 4, hence the default of 4 and M4.
- **The player's PC.** Encoding costs about 0.1 to 0.14 s of one core a picture: about 0.5 core at 4 a second, against
  0.25 today. Covered by D9's cost rule, the ceiling, and `?most`.
- **The home network.** 4 pictures a second of 4.7 to 6.8 MB is 19 to 27 MB a second, against the 40 measured, which could
  slow the game's own connection. Covered by W4's ping to the Mac, not by looking at the game's traffic (CLAUDE.md).
- **Readers that count wrongly.** A tool that took without reading would raise everyone's pace; only `SharedInput` takes.
- **Held answers.** A POST held for up to 1 s keeps one daemon server thread busy (`:137`); criterion 6 covers stopping.
- **A picture made ahead is a little older when read** (about 50 ms at home). The higher rate outweighs it (D6);
  criterion 13 bounds it.

### What the server spec should change (not edited here)

In `.../2026-12-05-the-rest-of-the-leafpeek-server-once-the-owner-chooses-how-pictures-are-taken/spec/spec.md`:
- **Decision 2** (line 189) becomes the mechanism, not a number: "The host process taking a picture sets the pace, from a
  worker". Its ceiling waits for the server's own costing and part 6's measurements. Fact 2 (lines 123-125) stays as the
  measurement it was.
- **"Pictures"** (lines 516-520): drop "at most one new picture every 500 ms". The session service sends the page a message
  when the host process takes a picture, meaning its whole-picture slot was written; the worker makes the next on it.
  Since the upload crosses the internet, part 4 should allow two pictures made and not yet taken (the request's "one or
  two"), where the home share needs one. The "again" rule stays, counted from the start of a send.
- **The limit of 10 pictures a second** from a client (lines 379-380, criterion 33) stays as a limit on misbehaving
  clients, apart from the pace.
- Part 4's dated note already says it takes this scheme. Part 6 should say whether the same message paces each area.

## Review round 1, 2026-12-21

- **C1:** D1 keeps a growing `taken`, set to the tuple given, under the lock, writing outside it; criterion 2 tests races.
- **C3:** D4 waits on a new `used` count set in `next`, ended by `close`; Goal 3 states the real bound (three places).
- **C5:** `AGAIN_MS` counts from a send's start (D2); criterion 11 has a still window; 12 counts production apart.
- **C6:** references corrected; `upload_ms` joins the age (D6); `latest()` gains `watch` and the timing headers (D3).
- **B1:** D9's benefit needs M1's measures or 100 ms less delay; with neither, the ceiling is 2.
- **B2:** default ceiling 4; the counting rules are in Risks; M4 always runs, as a collection task.
- **B3:** the 204 carries `X-Holds: taken`; without it the page keeps 500 ms; criterion 14 tests both mixes.
- **S1:** D9 counts the share's Python and `_Total`, and the ping's 90th percentile and most.
- **S2:** D4 says how `close` and `Engine.stop` end the wait; criterion 13 bounds the age at `--reader-ms 400` too.
- **S3:** D6 spells out age, half the gap and delay, with today's and the expected numbers.
- **S4:** the tests and tool checks that change are named (criteria's opening lines).
- **S5:** `browser-check --shared` watches (D3, A7).
- **X1:** "What the server spec should change" gives decision 2 the mechanism, not a number.

### For the owner to confirm

- **A1.** The ceiling is 4 a second by default, with `?most=N` (1 to 4) on the page's address to lower it.
- **A2.** The cost rule in D9: one core more for Chrome and the share, 15 points more for the whole PC, ping 90th
  percentile under 20 ms and most under 100 ms, no stutter.
- **A3.** The benefit rule in D9: M1 shows 4 telling more than 2 and the Mac reads over 2.5 a second, or 100 ms less
  delay. Otherwise the ceiling goes back to 2.
- **A4.** With nobody reading, about one picture a second instead of two (`UNTAKEN`, 1 s).
- **A5.** With several readers, the fastest sets the pace.
- **A6.** One picture made ahead for the home share, two for the server.
- **A7.** `browser-check --shared` watches, so it gets about one picture a second when nothing else reads.
- **A8.** M4 needs `leafpeek run --rate 8` for its recording, a development option added here.
- **A9.** Whether the PC and the Mac are on Wi-Fi or wired is not known; the network figures assume Wi-Fi.
