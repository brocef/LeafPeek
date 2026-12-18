---
verdict: accepted
judges: 2
decided-by: "Brian Cefali (standing rule, 2026-12-13)"
---
# QA round 1

Accepted under the owner's standing rule for items that are not features. The owner did not run anything. The orchestrator ran the real
programs on the Mac from this branch, with a throwaway data folder and a headless Chromium. The full suite passed on b1a75c0b: 5,061 passed,
117 skipped. After main was merged in (172fe055, which brought two test files and a design section), seven related test files: 369 passed.

- **Folder read-only, Text size changed to 1.5:** passed. The field said "Not saved; see the notices.", a notice said that `settings/core.yaml` could
  not be saved and why, and the file still held 1.0.
- **Folder writable again, another setting changed:** passed. Both fields said "Saved", and the file held both values.
- **One difference from the plan:** it names Capture delay, which `browser-app` does not have. Font set, of the same file, was used instead.
- **Not tested:** a full disk.
