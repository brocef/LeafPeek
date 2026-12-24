---
verdict: accepted
judges: 1
---

# Review round 1

- **Reviews of the code:** an independent reviewer and Codex for the server's part, the orchestrator and Codex for the page's (implement round 1).
- **What was open:** the deletion has to take both storages in which the browser keeps a plugin's data. `2026-12-23-web-app-a-second-copy-of-what-plugins` built that, with its order and with tests in which each wrong order fails.

Merged into `main` as b70bc367 and 5672c1ca. Online at the official site since 23 December 2026, 23:29 EST.

**Only the owner can test** the deletion of a real account on the real site (`spec/qa-plan.md`).
