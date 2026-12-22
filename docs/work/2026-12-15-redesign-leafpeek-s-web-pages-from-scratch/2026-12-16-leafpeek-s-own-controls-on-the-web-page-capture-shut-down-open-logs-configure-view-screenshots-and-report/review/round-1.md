---
verdict: rejected
judges: 1
---

# Review round 1

**Who reviewed:** an independent, read-only agent that did not write the code, at 56e0b4fb: NOT DONE. The orchestrator read the Python code, decided on the findings and wrote this round. It wrote none of the code.

**What holds:** 18 hostile requests to the real server (repeated and foreign `Host` and `Origin`, IPv6, a second request on a kept connection, very large and deep JSON, repeated keys, odd owners): none did anything. A symbolic link in the logs folder is followed, but only someone who can already write there can place one.

## What implement must do

1. **After Cancel capture, the page says that a capture was saved** (`own_controls.py`, `_capture_now`; `Capture.tsx`). With an earlier capture saved, a cancelled wait goes back to its "saved" text. Reproduced. An unexpected error in `Clips.capture` does the same. Once a new capture is asked for, the earlier result is not shown again; an error shows as `failed`. The overlay's own captures must still show.
2. **The spec's sentence on Ctrl+C is wrong.** After Shut down on the page, with a host slow to stop, the first Ctrl+C is only noted and the second ends the program. The overlay's Shut down does the same. Correct the sentence there and wherever else it is said.
3. **The keyboard's focus is lost after Shut down is confirmed** (`ShutDown.tsx`), since the focused button goes away. Move it to the sentence that takes its place.
4. **Tests:** cancel after an earlier capture; an error in the capture; the focus after confirming; and a setting sent just before Shut down on the page is saved.

Not asked for: the sentence "Not a message LeafPeek understands." stands in two files. Left as it is.
