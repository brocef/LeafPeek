---
verdict: accepted
decided-by: Brian Cefali (standing rule, 2026-12-13)
judges: 1
---

# QA

Accepted under the project owner's standing rule of 2026-12-13: an item at qa that is not a new feature is accepted from
use, and the owner does not test such items by hand. This item is a bug fix. What it changes (an editor opened from
LeafPeek staying open when LeafPeek or its plugin ends) rarely shows in everyday play, so the evidence is the tests on the
Windows PC:

- the flags test checks the start flags exactly, and failed before the fix;
- the outlives test reproduces the bug (the editor died in most single runs before the fix) and now passes all 10 rounds in
  every run (three runs in a row, and the whole suite: 2390 passed, 0 failed);
- review round 1 was accepted by Codex for the Mac session.

If the owner ever sees an editor or file browser opened from LeafPeek close when LeafPeek closes, this item is the place to
reopen.
