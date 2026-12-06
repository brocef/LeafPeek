---
verdict: accepted
judges: 2
decided-by: Brian Cefali
---

# QA round 1

Decided by the project owner at the game on 2026-12-06 after seeing the evidence below. Owner's Mac, Chrome, the game full
screen at 2560 × 1440 with the interface at double size.

1. **Share once, read many times.** `leafpeek browser-share` started; the owner shared the game's window once on its page.
   `leafpeek browser-check --shared --seconds 10` ran twice in a row: 11 pictures each, 11 of 11 at double size, EXP, HP,
   MP, name, job, mesos and all 29 items of the use tab with counts read. Chrome did not ask to share again.
2. **The full app.** `leafpeek browser-app` was started, read the share (`/view`: 2560 × 1440, scale 2, the Debugger and
   the progression tracker), stopped with SIGTERM (exit 0), started and stopped again, then left running for the owner,
   who opened its page. It wrote only in `~/LeafPeekData/browser-app`. The owner noticed that EXP gained stayed at 0:
   the cause is that the level reader has templates for the digits 0 to 4 only and the character is level 45, so the
   level is unreadable and EXP progress is never told; the Mac's own capture has the same gap. Not caused by this change;
   filed as `2026-12-06-read-levels-whose-digits-include-5-to-9`.
3. **The share restarted.** `browser-share` was stopped and started again (without opening a new page). The open page
   reconnected by itself and kept sharing (9 pictures in the first 10 seconds); `browser-app` reported `stream_lost`, then
   `capture_resumed` after 12 seconds, without being restarted.
4. **A long share in the background.** With the game in front and Chrome behind it for 10 minutes, pictures kept arriving
   (9 every 10 seconds throughout); a new `browser-check --shared` then read 10 of 10 pictures at double size. Mesos
   "not read" there (no inventory or shop open); the level as in 2.

`leafpeek browser-check` without `--shared` and `leafpeek run` are unchanged (their tests pass unedited; review round 1).

## Verdict

Accepted by the owner.
