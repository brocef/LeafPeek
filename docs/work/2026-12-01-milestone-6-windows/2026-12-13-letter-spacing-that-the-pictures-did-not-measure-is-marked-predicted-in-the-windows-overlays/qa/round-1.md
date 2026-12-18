---
verdict: accepted
judges: 1
decided-by: "Brian Cefali (standing rule, 2026-12-13)"
---
# QA round 1

Accepted under the owner's standing rule for items that are not features. The owner did not run anything. Main was at dac8939e, where the
full suite passed on the Mac (5,050 passed, 117 skipped).

There was no QA plan, so this goes by the request.

- **Passed:** the Windows letter files mark the spacing that no picture measured: nine marks, and nothing else in them differs.
- **Passed, on Windows, by the builder:** the tool itself wrote those files, and it lists the marked letters when it runs.
- **Passed, on Windows, by the builder:** 917 recorded frames read the same with the old files and the new ones.
- **Not run:** a later run that measures a marked letter. No new picture shows one yet; the automated test covers it.
