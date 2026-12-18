---
verdict: accepted
judges: 2
decided-by: "Brian Cefali (standing rule, 2026-12-13)"
---
# QA round 1

Accepted under the owner's standing rule for items that are not features. The owner did not run anything. There was no QA plan, so this
goes by the request: a program meant to outlive a plugin on Windows must not end with it.

- **Passed, on Windows, by the builder.** A program started as the plugins guide now says survived its group's end in every round, with
  both flags, also when the group ended at once (spec, "The cause, measured"; implement round 1).
- **Passed, on the Mac and on Windows.** A program started with the guide's call sends nothing to the plugin's message pipe and takes
  nothing from it (the new test, and a run by hand of the same call).
- **Not run:** a plugin by another author. The guide is the only thing that reaches them.
