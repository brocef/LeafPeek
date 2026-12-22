# The PC runs, as received (implement round 5)

The Windows PC's runs of this item, from W1 to round 4's reruns, copied whole from the notes the orchestrator kept as each
report arrived (criterion 16; review round 1, point 4). Nothing below was edited but this: the PC's lists of running programs were
left out of the repository afterwards, keeping only that no game or other heavy program ran; the other game is not named; and the two
computers' addresses are made-up ones (the owner's wish, 2026-12-22).

## What was received in full, and what only as a summary

- **W1 and W2** (and the reruns W1b and W1c): **received only as a summary.** The Windows session sent the results and the
  figures, not the printouts. Its full printouts stayed on the PC (`perf/W1.txt` and `W2.txt` in its own scratch folder) and
  were never passed to the Mac.
- **W4 and W5**: in full as sent: the counters, the ping, the share's twelve 10-second lines and the share page's lines as the
  owner typed them. W4's share page line was lost in the page's reload before W5. The Mac's minute lines are in round 2.
- **Round 2's clean reruns (R1 to R4)**: **partly a summary.** The pass or fail of each run, the processor counters and the
  program list are as sent; of the printouts, only the `record:` lines of the one case that lost pictures came, and some of
  them shortened, with "..." in place of their middle. The passing lines were described, not copied.
- **Round 3's reruns (R1 to R5)**: **partly a summary.** R2's records came whole, but for one line the Windows session put
  in short ("other reader questions ... connected within 1 ms", and the share's questions 130 to 135). The other runs: pass
  counts and counters only.
- **Round 4's reruns (R1 to R5)**: **partly a summary.** The pass counts, counters, the four `record: reader:` lines and the
  one failing line are as sent; the passing lines were described ("hidden 3.88-4.0"), not copied.

Checked before adding: the notes hold timings, counters, and made-up addresses in place of the two computers' own. No player, character or seller name, and no picture.

---

## From `w1-w2.md`

# W1 and W2 on the PC (faster-share 166f52ea, tools/check_share_page.py, game closed, only the branch's browser-share running)

- W1 (reader 150 ms), 10:25:40 to 10:29:23: 32 of 33 checks passed, exit 1. Failed: "worker, in front: ... every picture taken
  (criterion 12)": untaken 0.12 a second (one picture in the 8 s window; the limit 0.1 a second allows none), taken 3.5,
  pictures 3.62. The first measured case of the run; every later case untaken 0.0. Most at once 1 throughout.
  Other figures: worker 3.62 to 4.0 a second, PNG median 60 to 64 ms; made+uploaded+held median 80.5 to 99.5 ms;
  MOST_PER_SECOND 10 gave 5.88 a second; ?most=2, an old share and main's page all 2.0; no reader 0.88 to 1.0.
- W2 (reader 400 ms), 10:29:24 to 10:33:07: all 33 passed, exit 0. Worker 2.38 to 2.5 a second (the reader's pace),
  untaken 0.0 in every case, made+uploaded+held median 439.5 to 447 ms (limit 550).
- Asked the Windows session (10:4x) to run W1 twice more to tell a start-up stall of the test's reader from a real fault.
- Full printouts: the PC's scratchpad perf/W1.txt and W2.txt, and the peer messages of 2026-12-21.

## Reruns, and the other program (Windows session, 10:4x)
- Another game was open on the PC from 10:18:55 through W4's end, W5, W1, W2, W1b and W1c: 808 s of
  processor time by 10:43 (about half a core on average, likely in bursts). "Nothing else running" did not hold.
- W1b 10:34:55-10:38:40: 1 failed, exit 1: "a share from before (no X-Holds)": pictures 2.0, taken 1.12, untaken 0.88.
  "worker, in front" passed (4.0, untaken 0.0).
- W1c 10:38:40-10:42:29: 5 failed, exit 1: worker in front 3.12 a second (untaken 0.38); worker hidden untaken 0.12;
  MOST_PER_SECOND 10 3.38 a second (untaken 0.5). PNG median steady at 62-65 ms throughout.
- Decisions: not a start-up effect (W1b failed in a late case). W4/W5 count, noted: the cap rests on Chrome's own
  processor use and ping; the other game inflated W5's whole-PC total more than W4's, so that comparison is conservative.
  Asked for three clean W1 runs once the owner closes the other game, unpressed. Round 2 to reproduce on the Mac under made-up
  processor load and log each untaken picture (arrival time, the reader's asks), to tell the share from the test's reader.

---

## From `w4-w5-pc.md`

# W4 and W5 on the PC, as the Windows session sent them (2026-12-21)

The branch's browser-share ran from .claude/worktrees/faster-share at 166f52ea (main .venv's Python, PYTHONPATH the worktree),
`browser-share --network 192.168.1.10`, on 0.0.0.0:8772. The owner played; Chrome shared the game from
http://127.0.0.1:8772/. Another game was open on the PC from 10:18:55 on (found later): near W4's end and all of W5.

Counter notes from the Windows session: Get-Counter wrote "The data in one of the performance counter samples is not valid"
23 times in W4 and 24 in W5 (probably Chrome processes starting and stopping); the sums were still divided by 60, so the
per-process figures may be a little low. `\process(chrome)` is the sum over all Chrome processes as % of one core (16 cores).
`\process(python)` is browser-share alone.

## W4, ?most=2

The owner re-shared at about 10:16:45; the share showed 20 a 10 s from 10:16:30 on.

- Counter before: 10:17:09. W4 start 10:17:15, end 10:19:17.
- Processor before (_Total %): 7.95, 9.67, 10.83 (10:17:11, 10:17:13, 10:17:15).

```
\processor(_total)\% processor time: 18.6
\process(chrome)\% processor time: 70.9
\process(chrome-native-host)\% processor time: 0.0
\process(python)\% processor time: 1.6
\network interface(realtek pcie 2.5gbe family controller)\bytes sent/sec: 0.0
\network interface(intel[r] wi-fi 6e ax210 160mhz _2)\bytes sent/sec: 14,718,721.6
\network interface(realtek 8922ae wifi 7 pci-e nic)\bytes sent/sec: 11,440.1
\network interface(realtek 8922ae wifi 7 pci-e nic _2)\bytes sent/sec: 0.0
\network interface(realtek 8922ae wifi 7 pci-e nic _3)\bytes sent/sec: 0.0
\network interface(realtek 8922ae wifi 7 pci-e nic _4)\bytes sent/sec: 0.0
\network interface(realtek 8922ae wifi 7 pci-e nic _5)\bytes sent/sec: 0.0
ping: 120 answers, median 3 ms, 90th percentile 9 ms, most 74 ms
```

The share's last twelve 10-second lines:

```
20 pictures in the last 10 seconds; readers took 2.0 a second, and were given 14.3 MB a second.
20 pictures in the last 10 seconds; readers took 2.0 a second, and were given 14.2 MB a second.
20 pictures in the last 10 seconds; readers took 2.0 a second, and were given 12.5 MB a second.
20 pictures in the last 10 seconds; readers took 2.0 a second, and were given 14.8 MB a second.
20 pictures in the last 10 seconds; readers took 2.0 a second, and were given 14.2 MB a second.
20 pictures in the last 10 seconds; readers took 2.0 a second, and were given 13.6 MB a second.
20 pictures in the last 10 seconds; readers took 2.0 a second, and were given 13.7 MB a second.
20 pictures in the last 10 seconds; readers took 2.0 a second, and were given 14.4 MB a second.
20 pictures in the last 10 seconds; readers took 2.0 a second, and were given 14.4 MB a second.
20 pictures in the last 10 seconds; readers took 2.0 a second, and were given 14.4 MB a second.
20 pictures in the last 10 seconds; readers took 2.0 a second, and were given 14.3 MB a second.
20 pictures in the last 10 seconds; readers took 2.0 a second, and were given 14.4 MB a second.
```

About 7 MB a picture. W4's share page line ("Shared: …" at ?most=2) was lost in the reload before W5.

## W5, full pace (page reloaded without `most`)

The owner said it "Seemed fine": no stutter or lag compared with W4.

- Page reloaded and the game shared again at about 10:19:50; the share's lines went 15 → 36 → 40 a 10 s from about 10:20:00.
- Counter before: 10:21:00. W5 start 10:21:06, end 10:23:07.
- Processor before (_Total %): 16.61, 12.91, 19.42 (10:21:02, 10:21:04, 10:21:06).

```
\processor(_total)\% processor time: 19.2
\process(chrome)\% processor time: 114.8
\process(chrome-native-host)\% processor time: 0.0
\process(python)\% processor time: 2.9
\network interface(realtek pcie 2.5gbe family controller)\bytes sent/sec: 0.0
\network interface(intel[r] wi-fi 6e ax210 160mhz _2)\bytes sent/sec: 29,896,903.3
\network interface(realtek 8922ae wifi 7 pci-e nic)\bytes sent/sec: 11,291.3
\network interface(realtek 8922ae wifi 7 pci-e nic _2)\bytes sent/sec: 0.0
\network interface(realtek 8922ae wifi 7 pci-e nic _3)\bytes sent/sec: 0.0
\network interface(realtek 8922ae wifi 7 pci-e nic _4)\bytes sent/sec: 0.0
\network interface(realtek 8922ae wifi 7 pci-e nic _5)\bytes sent/sec: 0.0
ping: 120 answers, median 5 ms, 90th percentile 9 ms, most 13 ms
```

The share's last twelve 10-second lines:

```
40 pictures in the last 10 seconds; readers took 4.0 a second, and were given 28.8 MB a second.
39 pictures in the last 10 seconds; readers took 3.9 a second, and were given 28.1 MB a second.
40 pictures in the last 10 seconds; readers took 4.0 a second, and were given 28.9 MB a second.
40 pictures in the last 10 seconds; readers took 4.0 a second, and were given 28.9 MB a second.
40 pictures in the last 10 seconds; readers took 4.0 a second, and were given 28.9 MB a second.
40 pictures in the last 10 seconds; readers took 4.0 a second, and were given 28.9 MB a second.
39 pictures in the last 10 seconds; readers took 3.9 a second, and were given 28.1 MB a second.
39 pictures in the last 10 seconds; readers took 3.9 a second, and were given 28.1 MB a second.
39 pictures in the last 10 seconds; readers took 3.9 a second, and were given 28.1 MB a second.
40 pictures in the last 10 seconds; readers took 4.0 a second, and were given 28.8 MB a second.
40 pictures in the last 10 seconds; readers took 4.0 a second, and were given 28.8 MB a second.
40 pictures in the last 10 seconds; readers took 4.0 a second, and were given 28.8 MB a second.
```

The share page's lines, as the owner typed them:

- Shortly after the reload: "Shared: 85 pictures sent, about 3.0 a second", then "Shared: 85 pictures sent, about 3.9 a second".
- At the end of W5: "Shared: 715 pictures sent, about 4.0 a second, the last 2560 × 1440."

## The Windows session's comparison

- Pictures a second: 2.0 → about 4.0, flat at 4.0 (the spec's ceiling of 4, `MOST_PER_SECOND`).
- Chrome: 70.9 → 114.8 % of one core (+43.9; D9's limit is at most 100 more).
- Wi-Fi sent: 14.7 → 29.9 MB a second.
- Ping median 3 → 5 ms; 90th percentile 9 → 9 ms; worst 74 → 13 ms.
- Whole PC: 18.6 → 19.2 % (W5 with the other game open throughout, W4 only near its end).

---

## From `clean-reruns.md`

# Faster share round 2 (6b661beb): clean PC reruns, 2026-12-21

From the Windows session's summary message. Full printouts follow in later messages.

Conditions: no game of any kind. Started 12:46:16, a minute after both games closed.
Busiest programs over 5 s at 12:46:10: the system 33.6 % of one core, every other program 16 % or less, no game and no
other heavy program (the program list is left out of the repository). Processor _Total before R1: 5.65 / 0.46 / 3.11 %.

- R1 (check_share_page.py): exit 1, 1 check failed (sharing again on the same page).
- R2: exit 0. R3: exit 0. R4 (--reader-ms 400): exit 0.
- Every worker in front / hidden / shown again, ?most=2, MOST_PER_SECOND 10, no-X-Holds, page-from-main and
  no-MediaStreamTrackProcessor case: untaken 0.0 a second in all four runs. MOST_PER_SECOND 10 reached 5.75 a second in R1.
- Conclusion: the W1/W1b/W1c losses were the other game's load. Criteria 12 and 13 pass in every pace case.

## New failure: sharing again on the same page (R1)

pictures_a_second 0.75, taken 0.0, untaken 0.75.
  untaken picture 29: arrived +800, page told {made_ms 166, upload_ms 3, send_ms 1010, png_ms 75}; its POST answered +1810 (untaken after 1 s, held 1011)
  reader: asked after 27 at -378, answered +3628 with a failure
  untaken picture 30: arrived +1895 ... held 1008
  untaken picture 31: arrived +3003 ... held 1009
  share: question after 27 came +4136, answered +4136 with 32
  share: question after 32 came +4291, answered +4341 with 33
  reader: asked after 27 at +4136, answered +4139 with 32
  reader: asked after 32 at +4290, answered +4354 with 33
R2 same pattern but passed (taken 0.75, untaken 0.75):
  reader: asked after 32 at +865, answered +4875 with a failure
  untaken picture 34: arrived +2033 ... held 1008
  untaken picture 35: arrived +3121 ... held 1015

Windows session's reading: a reader question asked before the re-share stays parked across it; nothing new wakes it,
so new pictures are held 1 s and dropped until the stale question times out (~4 s). Suggests the test also require taken > 0.

## Part 2 (second message)

Counters before each run (processor _Total %, three readings 2 s apart):
- R1 12:46:16: 5.65, 0.46, 3.11
- R2 12:49:53: 4.33, 7.42, 9.18
- R3 12:53:31: 4.81, 3.22, 0.25
- R4 12:57:08 (--reader-ms 400): 1.08, 2.27, 3.04
All ended by 13:00:50. Every other line in R1-R4 was a pass with untaken 0.0, apart from sharing again (R2 passed with untaken 0.75).

R2 records, all in the sharing-again case:
  untaken picture 33: arrived +959, page told {made_ms 66, upload_ms 3, send_ms 6, png_ms 57}; its POST answered +1961 (untaken after 1 s, held 1002); the next arrived +2033, telling this POST took 1007 ms at the page
  share: question after 28 came -109, answered -29 with 29
  share: question after 29 came +154, answered +212 with 30
  share: question after 30 came +386, answered +460 with 31
  share: question after 31 came +618, answered +710 with 32
  reader: asked after 28 at -125, answered -14 with 29
  reader: asked after 29 at +138, answered +232 with 30
  reader: asked after 30 at +385, answered +462 with 31
  reader: asked after 31 at +617, answered +712 with 32
  reader: asked after 32 at +865, answered +4875 with a failure
  untaken picture 34: arrived +2033 ... send_ms 1007 ... held 1008
  untaken picture 35: arrived +3121 ... send_ms 1014 ... held 1015
Key point: the reader waited "after 32" from +865, picture 33 arrived +959 and was not handed to it.
The share side has NO "question after 32" line: either the question never reached the share, or the share did not log it.

R3, R4: no record lines; sharing-again clean.
Program list at 12:46:10 (CPU seconds since start): left out of the repository; no game or other heavy program ran.
The branch's browser-share still runs on the PC; the Windows session will rerun after a fix.

---

## From `round3-reruns.md`

# Faster share round 3 (92ff1156): PC reruns, 2026-12-21 13:24:44-13:43:01

No game of any kind. Busiest over 5 s at 13:24:38: the system 22.5 % of one core, every other program 12.2 % or less (the
program list is left out of the repository).

- R1: exit 0, 33 pass. Counter 0.35, 0.68, 3.78.
- R2: exit 1, 31 pass, 2 FAIL. Counter 4.31, 4.60, 0.59.
- R3: exit 0, 33 pass. Counter 3.05, 1.78, 3.13.
- R4: exit 0, 33 pass. Counter 2.15, 1.95, 1.15.
- R5 (--reader-ms 400): exit 0, 33 pass. Counter 5.05, 3.37, 0.82.
Sharing again passed in all five.

## R2 records (whole)
record: untaken picture 82: arrived +7994, page told {'made_ms': 82, 'upload_ms': 3, 'send_ms': 5, 'png_ms': 67}; its POST answered +9003 (untaken after 1 s, held 1009); the next arrived +9080, telling this POST took 1014 ms at the page
record:   share: question after 78 came +7157, answered +7245 with 79
record:   share: question after 79 came +7404, answered +7492 with 80
record:   share: question after 80 came +7665, answered +7747 with 81
record:   reader: asked after 77 at +6909, answered +7004 with 78; connected +6910 from port 52557, the share accepted it +6910, read its GET +6910
record:   reader: asked after 78 at +7156, answered +7247 with 79; connected +7157 from port 54037, the share accepted it +7157, read its GET +7157
record:   reader: asked after 79 at +7403, answered +7513 with 80; connected +7404 from port 60917, the share accepted it +7404, read its GET +7404
record:   reader: asked after 80 at +7664, answered +7749 with 81; connected +7664 from port 59629, the share accepted it +7664, read its GET +7665
record:   reader: asked after 81 at +7910, answered +11920 with a failure; its connection was not made (TimeoutError: timed out)
FAIL  worker, hidden: 3.6 to 4.05 pictures a second, PNG under 300 ms, from the worker: every picture taken (criterion 12), never two sends at once  most at once: 1
record: untaken picture 137: arrived +6300, page told {'made_ms': 101, 'upload_ms': 3, 'send_ms': 110, 'png_ms': 62}; its POST answered +7308 (untaken after 1 s, held 1008); the next arrived +7397, telling this POST took 1013 ms at the page
record:   share: question after 130..135 came and answered at once (+5352 .. +6231)
record:   reader: asked after 131 at +5521, answered +5553 with 132; connected +5536 from port 56104, the share accepted it +5522, read its GET +5537
record:   reader: asked after 133 at +5875, answered +5908 with 134; connected +5891 from port 61356, the share accepted it +5876, read its GET +5891
record:   (other reader questions 130, 132, 134, 135 connected within 1 ms)
record:   reader: asked after 136 at +6399, answered +10408 with a failure; its connection was not made (TimeoutError: timed out)
record: untaken picture 138: arrived +7397, page told {'made_ms': 101, 'upload_ms': 3, 'send_ms': 1013, 'png_ms': 82}; its POST answered +8407 (untaken after 1 s, held 1010); the next arrived +8468, telling this POST took 1016 ms at the page
FAIL  MOST_PER_SECOND 10: 4.5 or more pictures a second: every picture taken (criterion 12), never two sends at once  most at once: 1

## Windows session's reading
Each question opens a new loopback TCP connection from a fresh port (4-6 a second). Once in a few hundred the connect hangs
for the reader's full 4 s. Windows loopback connect stall: SYN to a port in TIME_WAIT, or a full listen queue. Hint: 131 and
133 took ~15 ms to connect though "accepted" came first (client side). Untested.
Fixes suggested: (a) one HTTP/1.1 keep-alive connection; (b) short connect time-out (~300 ms) apart from the long-poll read,
with an immediate retry; (c) check QuietServer's request_queue_size (socketserver default 5). Fix in the real reader too.

---

## From `round4-reruns.md`

# Faster share round 4 (3afa616d): PC reruns, 2026-12-21 13:56:49-14:15:20

No game of any kind. Busiest over 5 s: the system 5.0 % of one core, every other program 2.2 % or less (the program list
is left out of the repository).
Pytest -k selection: 5 passed in 3.90 s. Counter 4.99, 1.75, 1.86.
- R1: exit 0, 33 pass. Counter 0.00, 1.65, 4.82.
- R2: exit 1, 32 pass, 1 FAIL. Counter 1.51, 2.09, 0.00.
- R3: exit 0, 33 pass. Counter 4.54, 0.52, 3.06.
- R4: exit 0, 33 pass. Counter 1.65, 0.41, 0.00.
- R5 (--reader-ms 400): exit 0, 33 pass. Counter 3.62, 0.48, 0.00.
connects_tried_again 1 in: R2 worker in front (3.75/s, taken 3.75); R2 window changes size (3.75, taken 3.5);
R3 worker shown again (3.75); R4 nothing changes with a reader (1.0, taken 1.0). All untaken 0.0.
record: reader: asked after 18 at +2126, first try to connect given up +2639, then connected +2639 from port 55079, answered +2643 with 19
record: reader: asked after 55 at +1163, first try to connect given up +1672, then connected +1673 from port 50371, answered +1688 with 56
record: reader: asked after 104 at +4415, first try to connect given up +4927, then connected +4927 from port 64505, answered +4931 with 105
record: reader: asked after 145 at +872, first try to connect given up +1384, then connected +1385 from port 52996, answered +1720 with 146
Second try connected within 1 ms every time; never both tries stalled. No picture untaken anywhere.
FAIL  worker, hidden: 3.6 to 4.05 pictures a second, PNG under 300 ms, from the worker  {'pictures_a_second': 3.38, 'changed': 27, 'png_ms_median': 68, 'png_ms_most': 76, 'again': 0, 'sizes': [(2560, 1440)], 'worker': [True], 'visible': ['hidden'], 'processor_a_second': 0.39, 'taken_a_second': 3.38, 'untaken_a_second': 0.0, 'connects_tried_again': 0, 'made_upload_held_ms_median': 96}
(criterion 10 pace floor). Other runs: hidden 3.88-4.0.


## Criterion 10: five more plain runs at 3afa616d (added by the orchestrator, 2026-12-21)

Asked for by review round 1, to see whether "worker, hidden" at 3.38 a second (round 4, R2) recurs. As received from the
Windows session, whole, apart from the program list: no game of any kind, runs 14:17:27 to 14:35:28; busiest over 5 s at
14:17:21 the system 18.1 % of one core, every other program 1.2 % or less (the program list is left out of the repository).
All five: exit 0, 33 of 33, no FAIL line. Only R1 had record lines.

R1: exit 0. Counter 2.42, 0.32, 5.29.
pass  worker, hidden: 3.6 to 4.05 pictures a second, PNG under 300 ms, from the worker  {'pictures_a_second': 3.88, 'changed': 31, 'png_ms_median': 68, 'png_ms_most': 81, 'again': 0, 'sizes': [(2560, 1440)], 'worker': [True], 'visible': ['hidden'], 'processor_a_second': 0.41, 'taken_a_second': 3.75, 'untaken_a_second': 0.0, 'connects_tried_again': 1, 'made_upload_held_ms_median': 102.0}
record: reader: asked after 78 at +7410, first try to connect given up +7921, then connected +7922 from port 64302, answered +7938 with 79
record: reader: asked after 64 at +925, first try to connect given up +1435, then connected +1436 from port 57072, answered +1439 with 65
(The two retries were in "worker, hidden" and in "without MediaStreamTrackProcessor, ?most=2, with the reader"; both passed.)

R2: exit 0. Counter 3.36, 3.06, 3.41.
pass  worker, hidden: 3.6 to 4.05 pictures a second, PNG under 300 ms, from the worker  {'pictures_a_second': 3.88, 'changed': 31, 'png_ms_median': 68, 'png_ms_most': 75, 'again': 0, 'sizes': [(2560, 1440)], 'worker': [True], 'visible': ['hidden'], 'processor_a_second': 0.39, 'taken_a_second': 3.88, 'untaken_a_second': 0.0, 'connects_tried_again': 0, 'made_upload_held_ms_median': 98}

R3: exit 0. Counter 0.28, 2.16, 1.72.
pass  worker, hidden: 3.6 to 4.05 pictures a second, PNG under 300 ms, from the worker  {'pictures_a_second': 3.88, 'changed': 31, 'png_ms_median': 69, 'png_ms_most': 78, 'again': 0, 'sizes': [(2560, 1440)], 'worker': [True], 'visible': ['hidden'], 'processor_a_second': 0.49, 'taken_a_second': 3.88, 'untaken_a_second': 0.0, 'connects_tried_again': 0, 'made_upload_held_ms_median': 96}

R4: exit 0. Counter 4.74, 0.00, 2.69.
pass  worker, hidden: 3.6 to 4.05 pictures a second, PNG under 300 ms, from the worker  {'pictures_a_second': 3.88, 'changed': 31, 'png_ms_median': 69, 'png_ms_most': 81, 'again': 0, 'sizes': [(2560, 1440)], 'worker': [True], 'visible': ['hidden'], 'processor_a_second': 0.44, 'taken_a_second': 3.88, 'untaken_a_second': 0.0, 'connects_tried_again': 0, 'made_upload_held_ms_median': 98}

R5: exit 0. Counter 0.00, 3.86, 0.21.
pass  worker, hidden: 3.6 to 4.05 pictures a second, PNG under 300 ms, from the worker  {'pictures_a_second': 3.88, 'changed': 31, 'png_ms_median': 70, 'png_ms_most': 84, 'again': 0, 'sizes': [(2560, 1440)], 'worker': [True], 'visible': ['hidden'], 'processor_a_second': 0.52, 'taken_a_second': 3.88, 'untaken_a_second': 0.0, 'connects_tried_again': 0, 'made_upload_held_ms_median': 90}

So "worker, hidden" ran at 3.6 a second or more in 12 of the 13 clean PC runs since round 3 (3.88 to 4.0 where the
rate was received); the 3.38 of round 4's R2, still unexplained, did not recur in the five runs after it.
