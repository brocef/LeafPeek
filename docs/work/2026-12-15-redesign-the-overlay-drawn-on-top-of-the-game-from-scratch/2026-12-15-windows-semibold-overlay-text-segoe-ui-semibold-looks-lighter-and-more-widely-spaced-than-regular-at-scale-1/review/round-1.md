---
verdict: accepted
judges: 1
---

# Review, round 1

The orchestrator read the difference (four files, e366748 against 1044de2): only the font asked of GDI changes, in one place
both measuring and drawing use; no new system call; no attribution lines. No findings. Merged into main (cfd07b7); the Mac's full
suite there: 3956 passed, 109 skipped.

**This changes the platform layer**, so design section 2 asks a person to review it against the rules: it waits at qa for the
owner.
