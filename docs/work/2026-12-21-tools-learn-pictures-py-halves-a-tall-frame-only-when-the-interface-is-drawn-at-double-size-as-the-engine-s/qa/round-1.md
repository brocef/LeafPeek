---
verdict: accepted
judges: 1
---
# QA round 1

This is a bug fix in a developer tool, not a feature. Under the owner's standing rule, a non-feature item at qa is accepted for the owner.

**Passed:** the orchestrator ran `frames()` from the branch's worktree (cd60959c), which imported its own `leafpeek`, read-only, on the recording `auto-session-20261204-105026`. That recording is 2560 × 1440 with the interface doubled. All 955 frames came out halved to 1280 × 720, as before.

**Not tested:** running the tool for real, since it rewrites `leafpeek/tables/pictures.json`.
