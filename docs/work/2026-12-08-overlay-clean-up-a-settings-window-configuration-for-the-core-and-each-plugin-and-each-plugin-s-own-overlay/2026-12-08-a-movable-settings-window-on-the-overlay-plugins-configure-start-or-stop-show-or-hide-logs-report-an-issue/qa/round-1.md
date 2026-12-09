---
verdict: accepted
judges: 1
---

# QA, round 1

Done by the project owner on 2026-12-09, on their Mac with the game open. LeafPeek was started with
`.venv/bin/leafpeek run` from the committed code (5b0a06e and later), with the three plugins that come with it on.

## The QA plan's scenarios

- 1-12 passed, as the owner reported: the toolbar; opening, moving and closing; the window keeping its size; nothing
  reaching the game; staying above plugin panels; the plugin list; Configure; Open logs; Report issue; the text size;
  Capture; and hiding everything.
- 13 (Shut down) passed in part. Shut down from the window ended LeafPeek, and it exited with status 0. LeafPeek was
  then started again. The owner had not hidden a plugin just before shutting down, and every plugin's settings file
  read `started: true` and `shown: true`, so the "a plugin hidden just before is still hidden" part was not exercised.
- 14 (remote overlay) not run.
- 15 (a data folder path with a space) not run.

## Why the parts not run do not block acceptance

- **13's hidden-plugin part:** test_host.py::test_a_setting_sent_just_before_stopping_is_written[False/True] covers
  it. It sends the setting just before stopping and checks that it is written, both with and without a queue.
  Review round 1 confirmed that `stop()` handles waiting messages before it ends.
- **14:** no second computer runs an overlay yet, since pairing does not exist. test_targets.py and
  test_settings_window_tools.py::test_the_remote_overlay_s_window_has_no_capture_and_closes_the_overlay cover the
  remote window's buttons, and test_report_issue_on_a_remote_overlay_writes_nothing_to_its_message_stream covers
  Report issue.
- **15:** test_desktop.py's 19 tests cover opening paths. Every path is passed as one argument with no shell, so a
  space is not split.

These three can be tried by hand later if wanted; they are not filed as items.
