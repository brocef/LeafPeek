---
verdict: accepted
judges: 1
---

# Review round 1 (29 December 2026)

Reviewed by an agent and by Codex at c55c73def. Neither found a way for an old price to stay longer than the 2 seconds of the safety drawing, or for the overlay to stay behind the game.

- **Mended, a test that was missing:** nothing tested `keep` while another window covers the game. Now all windows of the overlay go below a covering window and back above it, four times, by `keep` alone. Another new test takes each window off the screen behind the canvas' back. Four faults that slipped through before are caught.
- **Mended, an old fault:** after a clock that went back, the search for the game waited until the old time came again. It has a test of its own.
- **Rejected:** Codex' point that a window of the Windows test stays after a failure. Windows closes a thread's windows when the thread ends.
- **Known, left:** faults in what `canvas.rs` hands to the decision for the pixels to a point, the main screen's height and the place asked for are noticed by no test. The safety drawing limits the harm to 2 seconds. A button narrower than half a point is never kept, and costs what it costs today; there is none.
- **The run with 71 new drawings** is most likely the replay's timing: the looks were as many as before, and whether shapes are new is decided as before. Not proved.
- **Windows' part** passed a check of its types on the Mac. It was not run.

The merge waits for the full run on Windows. The real game, sleep and a second screen are in the QA comment.
