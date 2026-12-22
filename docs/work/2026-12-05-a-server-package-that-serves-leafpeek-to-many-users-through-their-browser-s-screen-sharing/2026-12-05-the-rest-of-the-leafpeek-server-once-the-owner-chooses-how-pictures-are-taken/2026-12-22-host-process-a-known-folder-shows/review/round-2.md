---
verdict: accepted
judges: 2
---

# Review round 2

**Who reviewed:** the orchestrator, who wrote none of the code, read the corrections and tried round 1's three leaks again: all are closed. The independent reviewer of round 1 did not look again.

- **Full run at 539fb4eb**, main included (`tools/test.py`), its output read first: 9644 passed, 154 skipped, none failed; timing 111 passed, 2 skipped; exit 0.
- `leafpeek/platform/` and the dependencies: no difference to main.
- **Finding 1:** the decoded copy decides where a folder ends. `/data/accounts/17%30` stays, as it is `170`.
- **Finding 2:** codes of one letter are not decoded any more, which is simpler than the copy the reviewer proposed.
- **Finding 3:** the undivided copy is searched too. **Finding 4:** said in `docs/plugins.md`.
- **The worker's comparison** with the version before, 260,000 texts with a folder: nothing that was hidden shows. Times are unchanged.

**Accepted:** in LeafPeek's own lines a few made-up texts without a folder are shortened too, such as `~%22HP/MP`. It hides more, not less.

**Left, and listed in `docs/displays.md`:** `#top` or `+now` after a folder, a Windows path quoted three times, other codes, and what a plugin writes about folders LeafPeek does not know.

**Capabilities:** `host/process` says what the code does.
