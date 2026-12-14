# A time limit for the Development plugin's waiting states

Rewritten 2026-12-14 from the evidence, with the owner away, into the stage's five sections. The text as first filed is kept
under References. Assumptions are marked **(assumption)**.

## What and why

The Development plugin's panel waits for the host's `collected` answer after each request it sends: a task capture, a Start
Recording, a report from the Report menu, and a discard from Discard Last. While it waits it is in a waiting state:

- **Start Recording**: the row says `starting the recording`, then `recording m:ss of m:ss` with Stop Recording, until the
  recording's `saved` or `failed` (`Panel.recording`, `Panel.since`).
- **Report**: the menu says `Saving the report…` (`Menu.level == "saving"`), and while it does, the task's Capture and Start
  Recording are hidden (`Menu.busy`).
- **Discard Last**: the row says `Discarding <name>…`, and Previous and Next are hidden (`Panel.discarding`; noted in this
  item's comment of 2026-12-13).
- **Capture**: no row of its own, but Discard Last stays hidden on that task until the answer (`Panel.capturing`).

If the answer never comes, the panel stays in that state until the plugin is turned off and on. Turning it off and on works
because each run builds a new panel (leafpeek/devtools/development/main.py, at `hello`), but the owner has no way to know
that is the fix. No case is known today in which the host loses an answer within one run **(assumption: this is a safety net;
the host drops an answer only when no run of the plugin is there to take it, leafpeek/host/plugins.py `Running._answer`)**.

Asked for: after a time without an answer (longer than any save takes; for a recording, its own longest time plus a margin),
the panel leaves the waiting state and shows a red line saying no answer came, so the owner can try again. An answer that
arrives late is still shown and counted.

Two more gaps of the same kind:

- **An answer for another run.** An answer can reach a later run of the plugin than the one that asked: after a crash and a
  restart, an older report's `collected` reaches the new run, and `Panel.answered` calls `Menu.answered`, which closes the new
  run's open menu or countdown and shows the old text. The same can happen to a recording's or a discard's answer. An answer
  should end only the waiting state it belongs to.
- **Captures of two tasks at once** (moved here 2026-12-14 from
  leafpeek.work/2026-12-13-task-folders-and-discard-last-small-leftovers-from-the-code-review, since it is the same field):
  `Panel.capturing` holds one task. Capture task A with no countdown, capture task B, go back to A while A is still being
  written, and Discard Last shows on A; the collector refuses that discard, so nothing is lost. No test checks that Discard
  Last is hidden during a capture with no countdown.

## Product changes

For the developer (the Development plugin exists only in development mode, in a copy of the repository):

- After a time with no answer, each waiting state ends by itself: `starting the recording`, `recording …`, `Saving the
  report…`, `Discarding <name>…`, and the hidden Discard Last after a capture. A red line says that LeafPeek did not answer
  and what to check, and the buttons come back.
- An answer that comes after that is still shown (and recounts the task), but changes no state.
- An answer meant for an earlier run of the plugin no longer closes the current run's menu, countdown or waiting row.
- Discard Last stays hidden on every task with a capture still being written, not only the last one captured.

## Out of scope

- Changing how the host answers, or adding fields to `collect` or `collected` **(assumption: the panel can match answers well
  enough from what the messages already carry; the spec checks this)**.
- Stopping a recording or a save that seems stuck: the panel only stops waiting; the host keeps its own limits (a task
  recording ends at its longest time).
- The task-folders and discard leftovers that stay in the other item.

## Constraints

- Works the same on the Mac and on Windows: the panel's clock is the time in the host's states, as for its countdowns.
- The plugin protocol is unchanged.
- Low priority; no deadline.

## References

- `leafpeek/devtools/development/tasks.py` (`Panel.recording`, `Panel.capturing`, `Panel.discarding`, `Panel.tick`,
  `Panel.answered`) and `leafpeek/devtools/development/menu.py` (`Menu.busy`, `Menu.answered`): the waiting states.
- `leafpeek/host/collecting.py` and `leafpeek/frames/clips.py`: how long each answer can take (a report and a discard on
  threads of their own; a discard retries for about 1.5 seconds on a Windows lock; a recording ends at its longest time).
- This item's comment of 2026-12-13: the discard's waiting state, and the time it can take.
- leafpeek.work/2026-12-13-debugger-plugin-a-report-menu-that-captures-the-screen-with-what-leafpeek-read-for-things-it-failed-to:
  the Report menu, whose spec named this gap ("The panel waits for ever") and whose code reviews found the busy menu and the
  answer for another run.
- leafpeek.work/2026-12-13-task-folders-and-discard-last-small-leftovers-from-the-code-review: the leftovers item, which lands
  first, and from which the captures-of-two-tasks gap moved here.
- Reference material: asked; none provided (the owner is away).

### As first filed (2026-12-13)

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

Origin: spec review round 1 of the Report menu item, 2026-12-13 (orchestrator's decision J).
