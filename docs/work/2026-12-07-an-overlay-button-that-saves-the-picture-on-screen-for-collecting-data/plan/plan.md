# Plan

One item, one session; the parts are small and depend on one another.

1. `leafpeek/frames/clips.py`: `Clips.capture()` and its message (`captured`, with the clock reading it was set
   at). Name chosen and `RecordingWriter` made under the lock; the frame written on a thread; on failure the
   half-made folder is removed and the message names the error.
2. `leafpeek/host/diagnostics.py`: `Watcher.notice` shows the capture's message for 5 seconds.
3. `leafpeek/host/screen.py`: `Screen(..., capture=None)`; the Capture button before Shut down.
4. `leafpeek/tools/run.py`: pass `clips.capture`.
5. Tests: criteria 1 to 6 in `tests/test_clips.py` and `tests/test_host.py`.
6. Documents: `docs/plugins.md`, `README.md`, `docs/recordings.md` (how captures are named and sorted); the
   overlay capability's record if its wording needs it.
7. `.venv/bin/pytest`, `leafpeek check-rules leafpeek/`, `tcw validate`.
