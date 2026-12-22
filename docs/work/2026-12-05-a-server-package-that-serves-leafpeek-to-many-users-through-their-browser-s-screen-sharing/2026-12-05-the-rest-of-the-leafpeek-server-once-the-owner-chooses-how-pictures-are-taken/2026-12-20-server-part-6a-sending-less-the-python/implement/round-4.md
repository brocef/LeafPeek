# Implement, round 4

Branch `server-part-6a`, worktree `.claude/worktrees/server-part-6a`, on the owner's Mac. Steps 8 and 9 of the plan, the last two. It answers no rejection.
`origin/main` was merged first (eb6aa9ca), without conflicts.

## Criterion 19: the owner's browser pictures

**Every value read from an `H` equals the full-size picture's. No difference, in no reader.**

A script outside the repository sent the kept pictures through the built `Process` and engine. Its sender was written from the spec's sections 7 and 12 and from `W`, not from the built halving. Beside it
the same pictures went as `P`, as today. The pictures count as half a second apart.

| | |
|---|---|
| Pictures | 545: the share's 400, 95 of two shorter shares of the same day, 50 of 12 browser checks |
| Sizes | 2560 × 1440 (511), 2732 × 1592 (2), 1366 × 796 at normal size (32) |
| Scenes | about 60 player shops, 7 map titles; 30 times over 40% of the picture changed from one to the next |
| Messages | 16 `P`, 12 first wholes, 131 wholes, 386 parts; none refused |
| Values compared in `H` | 9,188 equal, 0 different (a value that both leave unread counts as equal) |
| Areas compared | 5,540 equal, 0 different |
| Values accepted by both engines at the same moment | 8,367 equal, 0 different; all events the same in all 16 sessions |

- **Again with each `W` reaching the sender one picture later:** 9,127 equal, 0 different.
- **Not counted as differences:** 150 values of panels that were lost in a part (all of descriptions). In 92 of them the full-size picture gives a value: the description had moved or another had opened. None was lost
  while it lay in its place. 1,242 values were not looked for.
- **Descriptions** read: 107 of the 279 that full-size pictures give, 73 of 214 on the 400 pictures alone.

**The rate**, with OpenCV's sizes times 1.27 and the strips (pass mark 4.0 in every run of 120 pictures):

| Megabits a second | Mean | Worst 120 pictures |
|---|---|---|
| the 400 pictures, sent as two halves of 200 | 3.21 and 3.39 | 3.22 and **3.57** |
| the share of 88 pictures | 3.88 | too short for one |
| today, whole PNGs | 81 to 88 | |

**Size and time at 2560 × 1440** (the 495 shop pictures), median and 95th percentile. Two processes ran side by side; the Mac's load was 5 to 6.

| | An `H` | A whole | A part | Today's `P` |
|---|---|---|---|---|
| KB | 142, 568 | 462, 953 | 117, 253 | 5,378, 5,607 |
| taking, ms | | 12, 17 | 10, 11 | 43, 46 |
| reading, ms | | 35, 56 | 25, 46 | 37, 59 |
| both, ms | 39, 64 | | | 80, 99 |

At 1366 × 796, 26 `H`: 23 KB in the median (872 at the 95th percentile, first wholes among them) against 2,220; the time is about today's (71 against 73 ms).

**Not covered:** hunting, scrolling, a real browser as the sender, a real upload. The share's pictures are of one evening and one player.

A mistake of the script on the way: it first sent no `B`, so Windows pictures were read with a Mac's letters and no description was read. The numbers above are with `B`.

## Criterion 18

- `tests/test_parts_timing.py`, five tests marked `timing`, each the fastest of five tries: noise in four channels as a whole and with 16 places as large as the picture (26 and 27 ms, limit 60); taking and
  reading a part against a full-size picture (19 against 41 ms); the strip's comparison (2.4 ms, limit 20); two pictures made to take long are refused (under 20 ms).
- Broken on purpose, each seen to fail: no limit on chunks, none on unpacking, a slow step in taking, a slow comparison.
- The 60 ms for a plain `H` and the 500 `H` at once were tested in round 3.

## The lock

While a `P` is unpacked, the engine's report on the picture before waits for all of it (12 tries each; a real picture, tiled in memory):

| Size | Median, most |
|---|---|
| 2560 × 1440 | 45, 46 ms |
| 3024 × 1964 | 76, 78 ms |
| 3456 × 2234 | 94, 96 ms |
| 5120 × 2880 | 175, 179 ms |

The thread that writes views waits for the same lock when it asks for `W`. An `H` is unpacked before the lock, which it holds for one copy (under 1 ms). With `--less` a `P` is rare, and pictures come every 500 ms. Not changed.

## Recovery

Made pictures, half a second apart, seconds from the change until all values are right. No old value was shown as current in any case.

| | Seconds |
|---|---|
| a panel closes | 0 |
| a panel opens or moves, still world | 0 to 1.5 |
| the same, world scrolling | 0 to 3.5 (by the rule, up to 5) |
| a window dragged for 3 seconds | 2.0 from the first move |
| the window resized, once or 6 times in 3 seconds | 0: each new size goes as a `P` |
| a loading screen of up to 4.5 s, back to the same map | 0 |
| a loading screen of 6 s, the same map | 0 or 5.5 |
| a loading screen of 0.5 to 4.5 s, to another map | 0 to 4.5 |

**The last two are a limit of the rule, not of the code.** All panels were lost, so parts hold nothing; the wished `whole` still waits, since 40% or more changed. A sender that meets a wished `whole` at once while
`places` is empty would end it. That is a change of the spec's section 7 and part 6b's work: reported, written in the spec's risks, not made.

## Documents and records

- `docs/displays.md`: "Sending less" (`W`, `H`, when a whole goes, how to halve, the strip, what a refusal means, what lies between sender and process), `--less`, and `H` and `W` in the table. A test holds its examples to the code.
- `docs/design.md`: sections 5.5 and 15. The spec's risks and the plan are corrected.
- Capabilities `host/process` and `frames/areas-only` (now Partial), taxonomy `host-process`.
- A release note. The plan said none; `--less` is a new option of a command.
- **Not changed:** `docs/compatibility.md`. No way in which a player's pictures arrive changed, and no reader's limits. Part 6b fires it.

## What the spec or plan got wrong

- The limit after a loading screen to another map was not named.
- The plan left out the release note.

## Test results

- The tests of parts, asking, the check strip, the host process, host, engine, state, the status bar and the fixed-sleeps check, `-n 2`: **983 passed**.
- Their timing tests, in one process: **19 passed**.
- `check-rules leafpeek/` exits 0; `tcw validate`: 0 errors. Nothing under `leafpeek/platform/` and no dependency changed.
- The full suite was not run.

## Not checked

Windows, for these two steps. A real browser and upload (part 6b).
