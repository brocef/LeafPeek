# A time limit for the Development plugin's waiting state

The Development plugin's panel waits for the host's `collected` answer after a task capture, a Start Recording and (with the
Report menu item, leafpeek.work/2026-12-13-debugger-plugin-a-report-menu-that-captures-the-screen-with-what-leafpeek-read-for-things-it-failed-to)
a report. If that answer never comes (the host lost it, or the plugin was started again in between), the panel stays in its
waiting state for ever: "starting the recording", or "Saving the report…", with no way out except turning the plugin off
and on (leafpeek/devtools/development/tasks.py, `Panel.recording`, `Panel.answered`).

Asked for: after a time without an answer (longer than any save takes; a recording's own longest time plus a margin), the
panel leaves the waiting state and shows a red line saying no answer came, so the owner can try again. A late answer that
arrives afterwards is still shown and counted.

A report's lost `collected` also keeps the Report menu busy (`Menu.busy`, leafpeek/devtools/development/menu.py), which hides
the task's Capture and Start Recording until the plugin is turned off and on; the same time limit should end that (found in
the Report menu item's code review, 2026-12-13).

A report's answer can also reach the wrong run of the plugin: after a crash and a restart, an older report's `collected`
reaches the new run, and `Panel.answered` calls `Menu.answered`, which closes the new run's open menu or countdown and shows the
old text. A fix could match the answer to the report by its `about`, or ignore a report's answer unless the menu is "saving"
(found in the Report menu item's second code review, 2026-12-13).

## Origin

Spec review round 1 of the Report menu item, 2026-12-13 (orchestrator's decision J).
