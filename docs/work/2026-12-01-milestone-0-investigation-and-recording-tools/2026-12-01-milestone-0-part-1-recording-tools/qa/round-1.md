---
verdict: accepted
judges: 3
---

# QA round 1: Milestone 0 part 1, recording tools

Scenarios 1 to 7 of the epic's QA plan, run 2026-12-03 on the project owner's Mac with MapleStory Classic open at
1366 × 768, unless a line says otherwise. Recordings went to a temporary data folder, deleted afterwards.

1. **Install: passed.** The README's setup steps in a fresh clone gave Python 3.14.10 with Tk 9.0; `leafpeek --help`
   lists record, collect, recording, label, doctor and check-rules; 71 tests passed there.
2. **Doctor: passed.** Exit 0: recording allowed, the game window named, drawing size and captured size both
   1366 × 768. The permission was not really removed, since that means restarting the terminal. With the system's answer
   replaced by "not allowed", doctor names the setting to open and the application to allow, and exits 1.
3. **Recording: passed.** 600 s at 4 per second: 2,400 frames, no failures, no gaps, and the two notes typed at 15 s
   and 300 s.
4. **Interruptions: passed for the forced quit; the rest not run today.** A recorder killed with signal 9 left a
   readable recording of 23 frames. Minimising and closing need the project owner; they were run live on 2026-12-02
   (`m0-interruptions-3-2026-12-02`: `minimized` while minimised, then `window_lost` and `window_gone` on closing).
   The only later change to that behaviour is the 800 × 600 minimum window size, which a test covers; the project
   owner chose not to repeat the live run for it.
5. **Guided collection: passed.** A three-step session: instructions and window size shown at each step, countdown, one
   step redone, one ended early, one skipped, and a summary saying so. The 4 sampled frames carried the declared
   display settings and the recording was listed under `building`. With a step asking for 1920 × 1080, it said to set
   that size and did not start. Resizing the real window to continue was not tried; a test covers it. The answers were
   typed by a script.
6. **Labelling: not run today.** The project owner did it live on 2026-12-02: frames shown, values saved, a drafted
   label appearing, and frame 41 marked checked (still in that recording's `labels.jsonl`). The label code has not
   changed since the "next unchecked" fix made during that check, which the project owner then confirmed.
7. **Rules check: passed.** Exit 0 on `leafpeek/`; exit 1 on the test file that names `CGEventPost`.

The parts not run do not block acceptance: each was seen working live the day before, and what changed since has tests.
