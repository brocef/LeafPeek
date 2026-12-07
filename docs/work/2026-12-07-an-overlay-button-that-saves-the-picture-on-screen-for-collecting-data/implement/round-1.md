# Implement, round 1

Built as the plan says.

- `leafpeek/frames/clips.py`: `Clips.capture()` saves the newest kept picture that has pixels as a recording of
  one frame named `capture-YYYYmmdd-HHMMSS` (`-2`, `-3` … when taken). The name and the recording's folder and
  header are made under the lock; the PNG is written on a thread, which `close()` waits for. On failure the
  folder is removed. `captured` holds the message and when it was asked for.
- `leafpeek/host/diagnostics.py`: `Watcher.notice` shows the capture's message for 5 seconds (`CAPTURE_SHOWN`).
- `leafpeek/host/screen.py`: `Screen(..., capture=None)`; a Capture button before Shut down only when given.
- `leafpeek/tools/run.py`: passes `clips.capture`. `leafpeek overlay` passes none, so it has no button.
- Tests: five in `tests/test_clips.py` (criteria 2 to 6) and one in `tests/test_host.py` (criterion 1). Taking
  out the clean-up or the name numbering makes its test fail (checked).
- Documents: README.md, docs/plugins.md, docs/recordings.md. The overlay capability's name and gaps still hold,
  so its record is unchanged.

Criterion 7 needs a real capture and is left for QA.

Checks: `.venv/bin/pytest` 950 passed, 4 skipped; `leafpeek check-rules leafpeek/` clean; `tcw validate` 0 errors.
