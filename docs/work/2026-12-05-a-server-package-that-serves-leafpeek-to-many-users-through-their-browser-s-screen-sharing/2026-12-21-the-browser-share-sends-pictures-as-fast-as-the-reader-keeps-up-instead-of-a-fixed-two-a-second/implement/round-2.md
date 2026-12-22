# Implement round 2

Branch `faster-share`, worktree `.claude/worktrees/faster-share`, written on the Mac on 2026-12-21, unattended. This round
does plan step 9: it records the Windows results (W1, W2, two reruns of W1, W4, W5), applies D9, and looks into the pictures
the page check lost on the PC. No change under `leafpeek/platform/`, no dependency, and no product code changed.

It answers no rejection: there is none yet.

## What was done, step by step

1. **Recorded W1 to W5** (below), from the Windows session's reports as the orchestrator passed them on.
2. **Applied D9**: the ceiling stays 4 (`MOST_PER_SECOND` unchanged). Both rules held; the reasons are below.
3. **Added a record to `tools/check_share_page.py`** (commit 7c21381a). For each picture no reader took (criterion 12) it
   prints lines that begin with `record:`:
   - the picture's number, when it arrived, and what the page told (`made_ms`, `upload_ms`, `send_ms`, `png_ms`);
   - when its POST was answered and why: "taken", "untaken after 1 s", "the share stopping", "at once (no hold)" for the
     stand-in old share, or "early: neither taken nor timed out", which would be a fault in the share's hold;
   - when the next picture arrived, and how long the page says this POST took;
   - every taking question from one second before the arrival to one and a half after, twice: as the share saw it (came,
     answered, after which number, given which) and as the check's reader saw it (sent, answered, given which).
   - At most 5 pictures a case are shown in full. The function's docstring says how to read it.
   - Nothing the check measures or decides changed: the same cases, limits and counts.
4. **Ran the check on the Mac**: once quiet, three times under a made-up load, then twice with a deliberate break (below).
5. **Wrote the measured home rate and the decision** into design 5.5 and its section 19 line, `docs/displays.md`, the three
   capabilities' Gaps, and the release note (commit 7a3ef6df).

## Test results (run just now, 2026-12-21)

```
.venv/bin/pytest -q tests/test_no_fixed_sleeps.py tests/test_browser_share.py   ->  180 passed in 3.48s
python -m leafpeek check-rules leafpeek/                                        ->  No forbidden names found. (exit 0)
tcw validate                                                                    ->  0 errors, 0 warnings, 0 unresolved
grep -rniE "about (two pictures|twice) a second" docs/*.md docs/capabilities leafpeek   ->  prints nothing
```

No test file changed: the check is a tool with no tests of its own; its record was seen working by the two deliberate breaks.
The full suite is left to the orchestrator.

## W1 and W2 on the PC (criteria 10 to 15)

Branch at 166f52ea, game closed. Another game was open on the PC from 10:18:55 (found later), so "nothing else running"
did not hold for any of these runs: by 10:43 it had used 808 s of processor time, about half a core on average.

- **W1** (reader 150 ms), 10:25:40 to 10:29:23: 32 of 33 passed, exit 1.
  - Failed: "worker, in front", criterion 12: untaken 0.12 a second (one picture in the 8 s window), taken 3.5, arrived 3.62.
    It was the run's first measured case; every later case had untaken 0.0. Most at once 1 throughout.
  - Worker 3.62 to 4.0 a second, PNG median 60 to 64 ms, made + uploaded + held median 80.5 to 99.5 ms.
  - `MOST_PER_SECOND` 10: 5.88 a second. `?most=2`, the old share and main's page: 2.0. No reader: 0.88 to 1.0.
- **W2** (reader 400 ms), 10:29:24 to 10:33:07: all 33 passed, exit 0. Worker 2.38 to 2.5 a second (the reader's pace), untaken
  0.0 in every case, made + uploaded + held median 439.5 to 447 ms (limit 550).
- **W1b**, 10:34:55 to 10:38:40: 1 failed, exit 1. "A share from before (no X-Holds)": arrived 2.0, taken 1.12, untaken 0.88.
  "Worker, in front" passed (4.0, untaken 0.0).
- **W1c**, 10:38:40 to 10:42:29: 5 failed, exit 1. Worker in front 3.12 a second (untaken 0.38); worker hidden untaken 0.12;
  `MOST_PER_SECOND` 10: 3.38 a second (untaken 0.5). PNG median steady at 62 to 65 ms.

Judged: criteria 10, 11, 13, 14 and 15 hold on the PC (W1, W2). Criterion 12 is not yet shown on the PC: it failed in W1, W1b
and W1c with another game open, and passed in W2. See "Why pictures went untaken" for what is known.

## W4 and W5 at home (M3)

The branch's `browser-share --network 192.168.1.10` on the PC, the owner playing, Chrome sharing the game; on the Mac
`LEAFPEEK_DEVELOPMENT=1 leafpeek browser-app --share 192.168.1.20:8772 --network` from this worktree (started 10:16:06).
Another game was open near W4's end and all through W5.

**W4, `?most=2`** (10:17:15 to 10:19:17). Processor before (_Total %): 7.95, 9.67, 10.83.

```
\processor(_total)\% processor time: 18.6
\process(chrome)\% processor time: 70.9
\process(chrome-native-host)\% processor time: 0.0
\process(python)\% processor time: 1.6
\network interface(realtek pcie 2.5gbe family controller)\bytes sent/sec: 0.0
\network interface(intel[r] wi-fi 6e ax210 160mhz _2)\bytes sent/sec: 14,718,721.6
\network interface(realtek 8922ae wifi 7 pci-e nic)\bytes sent/sec: 11,440.1
\network interface(realtek 8922ae wifi 7 pci-e nic _2 to _5)\bytes sent/sec: 0.0
ping: 120 answers, median 3 ms, 90th percentile 9 ms, most 74 ms
```

- The share's twelve 10-second lines: each "20 pictures in the last 10 seconds; readers took 2.0 a second", given 12.5 to
  14.8 MB a second (about 7 MB a picture). The share page's line was lost in the reload before W5.
- The Mac's minute lines (the first from just before W4):

```
In the last 60 s, LeafPeek took 116 pictures, 1.93 a second. Age … median 301.5, 90th percentile 352.7; made 90 and 112; uploaded 4 and 6; held at the share 0 and 0; the trip 139.3 and 186.7; unpacking 68.7 and 81.9; waiting for the engine 0.1 and 0.1
In the last 60 s, LeafPeek took 119 pictures, 1.98 a second. Age … median 368.9, 90th percentile 426.8; made 113 and 131; uploaded 7 and 7; held at the share 0 and 0; the trip 159.5 and 216.5; unpacking 89.2 and 92.2; waiting for the engine 0.1 and 0.1
In the last 60 s, LeafPeek took 119 pictures, 1.98 a second. Age … median 377.7, 90th percentile 439.8; made 117 and 137; uploaded 6 and 8; held at the share 0 and 0; the trip 161.5 and 226.6; unpacking 90.3 and 92.8; waiting for the engine 0.1 and 0.1
```

**W5, full pace** (page reloaded about 10:19:50; measured 10:21:06 to 10:23:07). Processor before: 16.61, 12.91, 19.42.

```
\processor(_total)\% processor time: 19.2
\process(chrome)\% processor time: 114.8
\process(chrome-native-host)\% processor time: 0.0
\process(python)\% processor time: 2.9
\network interface(realtek pcie 2.5gbe family controller)\bytes sent/sec: 0.0
\network interface(intel[r] wi-fi 6e ax210 160mhz _2)\bytes sent/sec: 29,896,903.3
\network interface(realtek 8922ae wifi 7 pci-e nic)\bytes sent/sec: 11,291.3
\network interface(realtek 8922ae wifi 7 pci-e nic _2 to _5)\bytes sent/sec: 0.0
ping: 120 answers, median 5 ms, 90th percentile 9 ms, most 13 ms
```

- The share's twelve 10-second lines: 39 or 40 pictures in each 10 seconds; readers took 3.9 or 4.0 a second; given 28.1 to
  28.9 MB a second. So in real use, with the other game open, every picture that arrived was taken.
- The share page: "Shared: 85 pictures sent, about 3.0 a second", then "about 3.9 a second"; at the end "Shared: 715 pictures
  sent, about 4.0 a second, the last 2560 × 1440."
- The owner: "Seemed fine", no stutter or lag compared with W4.
- The Mac's minute lines over W5 (the first from just after the reload):

```
In the last 60 s, LeafPeek took 133 pictures, 2.22 a second. Age … median 375.2, 90th percentile 415.3; made 121 and 136; uploaded 7 and 8; held at the share 0 and 0; the trip 163.8 and 194.4; unpacking 83.5 and 92; waiting for the engine 0.1 and 0.1
In the last 60 s, LeafPeek took 236 pictures, 3.93 a second. Age … median 352.7, 90th percentile 377; made 119 and 135; uploaded 7 and 7; held at the share 0 and 0; the trip 156 and 166.2; unpacking 72 and 77.4; waiting for the engine 0.1 and 0.1
In the last 60 s, LeafPeek took 239 pictures, 3.98 a second. Age … median 355.3, 90th percentile 375.6; made 124 and 139; uploaded 7 and 8; held at the share 0 and 0; the trip 153.5 and 161.6; unpacking 72.4 and 77.2; waiting for the engine 0.1 and 0.1
In the last 60 s, LeafPeek took 237 pictures, 3.95 a second. Age … median 351.7, 90th percentile 375.7; made 120 and 137; uploaded 7 and 8; held at the share 0 and 0; the trip 152.7 and 159.9; unpacking 71.9 and 78; waiting for the engine 0.1 and 0.1
```

Counter notes from the Windows session: Get-Counter wrote "The data in one of the performance counter samples is not valid"
23 times in W4 and 24 in W5 (likely Chrome processes starting and stopping); the sums were still divided by 60, so the
per-process figures may be a little low. `\process(chrome)` is all Chrome processes, in % of one core (16 cores);
`\process(python)` is browser-share alone.

## D9: the ceiling stays 4

**It helps** (A3). Both halves of the first rule hold, and the second rule holds too:

- M1 (round 1): reading every picture told more than one in two on every measure that reads (EXP, mesos, items, shop rows,
  descriptions, seconds to a map's name), and less on none that can be checked. map-change-3 and -4 stay the case to watch
  (one in 2 told more there, with no status bar to check against).
- The Mac read 3.93 to 3.98 a second in W5, over 2.5.
- The delay (age plus half the gap between pictures, D6): W4 about 373 + 253 = 625 ms (median ages 368.9 and 377.7, at 1.98 a
  second); W5 about 353 + 127 = 480 ms (351.7 to 355.3, at 3.93 to 3.98). About 145 ms lower, above the 100 the rule asks.

**It costs what the owner accepts** (A2), W5 against W4:

- Chrome plus the share's Python: 70.9 + 1.6 = 72.5 against 114.8 + 2.9 = 117.7, so 45.2 more (limit 100: one core).
- The whole PC: 18.6 against 19.2, 0.6 points more (limit 15). This comparison is cautious, not generous: the other game was
  open all through W5 and only near W4's end, so it raised W5's total more than W4's. The cap rests on Chrome's own processor
  use and the ping.
- Ping in W5: 90th percentile 9 ms (limit 20), most 13 ms (limit 100). W4's single 74 ms is under the limit too.
- The owner saw no stutter.

So `MOST_PER_SECOND` stays 4, and nothing in the page, the check or the texts changes its number.

## Why pictures went untaken on the PC

A picture goes untaken when no taking question reaches the share within `UNTAKEN` (1 s) of its arrival: the hold then ends,
the page sends the next picture, and the next replaces it.

**What the PC's figures already tell, before any record:**

- In W1b the failing case was the stand-in for an old share. There the share holds nothing (its `held` does nothing) and the
  page sends every 500 ms whatever the reader does, so the branch's `taken`, hold and `after=` play no part. Losing 0.88 of 2.0
  a second means the check's own program asked less often than every 500 ms about half the time: its reader thread, or the
  share's server thread answering it, which run in the same Python program.
- In W5, with the same other game open, the real reader on the Mac took every picture that arrived (39 or 40 arrived and 3.9 or
  4.0 taken in each 10 seconds). The product's share and page lost nothing in real use.

**The Mac runs** (Chrome 159, macOS 27.3, 18 cores; `browser-app` from the orchestrator left running; one check at a time):

| Run | Load | Result | Untaken in the 13 cases with a reader | Worker in front, hidden, shown again | `MOST_PER_SECOND` 10 |
|---|---|---|---|---|---|
| quiet | none (load average 2.8 before) | 33 of 33 passed | 0.0 in all 13 | 3.88 a second each, held median 94 to 100 ms | 6.25 a second |
| loaded 1 | 9 busy processes (`yes`), load average 10.2 at the end | 33 of 33 passed | 0.0 in all 13 | 3.88 each, held 73 to 78 ms | 6.25 |
| loaded 2 | the same, load average 10.1 at the end | 33 of 33 passed | 0.0 in all 13 | 3.88 each, held 75 to 80 ms | 6.25 |
| loaded 3 | the same, load average 9.8 at the end | 33 of 33 passed | 0.0 in all 13 | 3.88 each, held 75 to 78 ms | 6.25 |

- In every run `?most=2`, the old share and main's page gave 1.88 a second; "no reader" 0.88 to 0.9; most at once 1.
- The 9 busy processes were started by the script for each loaded run and stopped by their own process ids at its end; none
  was left afterwards.
- **It did not reproduce on the Mac**, quiet or with half its cores kept busy. No record line was printed in those four runs.

**The deliberate breaks** (no load), run through a small wrapper that patches one thing and then runs the check unchanged:

- **The share's hold removed** (`Share.held` returns at once, the answer still says `X-Holds: taken`), with `--reader-ms
  400`: 11 of 33 failed, exit 1. Criterion 12 failed in all four reader-paced cases (untaken 1.38 to 1.5 a second at 3.88
  arriving; 7.0 at 9.5 with `MOST_PER_SECOND` 10); the rate checks failed there and in three of the four "no reader" cases (3.9 a
  second; the worker's still window passed, since it sends again once a second whatever the share does). The record said, for each, "its POST answered +462 (early: neither taken nor timed out, held 0)", and the reader
  asking every 410 ms or so with no delay at either end.
- **The check's own reader stalled** (1.3 s before every 10th question), reader 150 ms: 9 of 33 failed, exit 1. Worker in
  front 2.88 a second with untaken 0.38; hidden 3.12 (0.38); shown again 3.12 (0.25); `MOST_PER_SECOND` 10: 3.5 (0.38); the
  old share 1.88 (0.25). The record: "untaken picture 10: arrived +215 … its POST answered +1221 (untaken after 1 s, held
  1006)"; the reader "asked after 9 at +129, answered +1440", while the share saw that question come only at +1438.
- The stalled reader gives figures much like W1c's (3.12 a second with 0.38 untaken; 3.38 with 0.5 at `MOST_PER_SECOND` 10)
  and W1b's failing old-share case. That fits a stall in the check's own program on the PC, but it is a likeness, not proof.

**Decision.** The record cannot yet say which part stalled on the PC, because the PC ran without it. Nothing points at the
product: the Mac does not reproduce it, W1b's loss happened where the product's hold plays no part, and W5 lost nothing in real
use with the same other game open. So no product change, and no change to the check's limits, cases or reader. The record stays
for the clean PC reruns. If those show the check's reader or its connection stalling (the reader's ask sent late, or sent in
time and reaching the share late), the next round makes the check count the share's own takes rather than its reader's timing;
if they show the share holding a POST while a question had come, that is a product fault, fixed with a test seen failing first.

**For the Windows session**, once the owner has closed the other game: three runs of
`.venv\Scripts\python tools\check_share_page.py` and one with `--reader-ms 400`, each with `Get-Counter '\Processor(_Total)\%
Processor Time' -SampleInterval 2 -MaxSamples 3` before it, on this branch at 7c21381a or later. Send back each run's full
printout, every `record:` line included, and the list of other programs using the processor (for example `Get-Process | Sort-Object
CPU -Descending | Select-Object -First 10 Name,CPU`) before the first run.

## What the plan or spec got wrong

- **The pictures are bigger than the spec says**: about 7 MB each at home (14.7 MB a second at 2 a second; 29.9 at 4), against
  the spec's 3.8 to 6.8 MB (4.7 and 5.4 on average). So 4 a second costs about 29 MB a second on the home network, above the
  Risks' 19 to 27. The ping stayed within D9's limits.
- **D6 expected the delay rule alone not to keep 4** (about 75 ms less, with a picture made ahead waiting about 50 ms). It fell by
  about 145 ms: the age fell rather than rose. "Held at the share" stayed 0 at home, so the picture made ahead never waited: the
  Mac's question was always there first. Unpacking was also quicker at 4 a second (72 ms median against 89 to 90).
- **"Game closed, nothing else running" did not hold** for W1, W2 and the reruns, and the other game was open in W5 and not in
  most of W4. The spec's steps say what to close but do not ask for a list of what runs; the Windows steps above now do.
- **The plan has no step for a failing check on the PC.** Round 2 added the record to the check instead of changing its limits.
- **Get-Counter's "not valid" samples** (23 and 24) were divided over all 60 samples, so the per-process figures may read a little
  low; the comparison between W4 and W5 is made the same way for both.

## Records changed

- Capabilities: `tools/browser-share` (Gaps: the measured home rate, size a picture, network load and Chrome's extra processor
  time), `plugins/progression-tracker` and `helpers/gain-messages` (Gaps: 3.9 to 4.0 a second at the new pace). No taxonomy
  change.
- Documents: `docs/design.md` (5.5's measured rate, and section 19's line with the D9 decision), `docs/displays.md` (the measured
  rate and network load), and the release note (4 a second measured at home).
- `tools/check_share_page.py`: the record of untaken pictures.

## Still open

- Criterion 12 on the PC, from the clean reruns above.
- W6 (`tasks/faster-share-eight.yaml`, the 8-a-second recording) has not arrived; it does not hold up review.
