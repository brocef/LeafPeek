# Plan: the same picture sent again by the browser share never counts a message twice

Built on Windows, on branch `resend-once`. Tests first, seen to fail. Only `tests/test_gains.py` and `tests/test_gain_messages.py`
run while the owner plays.

1. **Tests** in `tests/test_gains.py`. `Screen` gains `again(seconds)`, which shows the same lines once more at a later time.
   - The request's case, 1 s and 0.5 s apart: told twice (criterion 1).
   - After it, a real picture one step on, with a new meso line, tells only the mesos. The same with the lines much weaker or
     gone (criterion 2).
   - An item below `SURE`, resent, is not told; a later different picture reads it again and it is told once (criterion 3).
   - Pictures with no line read stay as today: a kept line still goes once it has faded.
2. **A test through the engine** in `tests/test_gain_messages.py` (criterion 5). One picture with two gain lines is made by the
   existing helper and given to an `Engine` on a `PushInput` three times, 1 s apart. The EXP is told once, and
   `state.picture_time` is the last time.
3. **The change** in `leafpeek/helpers/gains.py` (D1): `on_observation` keeps the lines last read, `self._seen`. When the new
   lines equal them, and one is read, it moves `self._time` and the kept lines' times on by the time since, and returns. A
   short comment says why: a picture that stands still shows a game that stands still, as when the share sends its last picture
   again.
4. **Documents**: the two gaps, design 8.4, and a release note.
5. **Checks**: `leafpeek check-rules leafpeek/`, `tcw validate`, and the two test files. The full suite waits until the owner stops.
   Then implement round 1, push, and tell the orchestrator.
