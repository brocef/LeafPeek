---
verdict: accepted
judges: 2
---

# Review round 1: task folders and Discard Last

**Who reviewed:** read-only reviewers that did not write the code. The spec and plan had two reviews before implementation
(the Mac adversarial spec reviewer and the Windows session's reviewer, which measured renames and locks on NTFS); all twelve of
their points were built. The code had the Mac adversarial code reviewer (Codex had reached its usage limit).

- Checked and sound: path safety (a result name must fullmatch `<task>-<digits>`); every failure path writes exactly one line
  and one answer, with no paths; `_writing` covers a result from before its folder exists to its end; `next_name` never hands
  out a discarded number; git calls are time-limited and their failures caught; the success line goes through the existing
  line writer (CRLF on Windows); a directory rename with a file held open is retried.
- One fix, made in implement round 2: a discard asked for once LeafPeek is closing is refused, so no discard thread starts
  that nothing waits for. Also folded in: `ls-tree` gets the full ref name.
- The tests fail without their code (the reviewer listed each); two gaps are recorded in the follow-up item.
- Suites: Mac whole suite 2561 passed, 46 skipped (round 1); after round 2, the three affected test files pass (222, 1
  skipped). Windows, criterion 14 step 1: 222 passed at e96d5a9, including the held-file test. Steps 2 and 3 (a real discard
  through `leafpeek run`) wait for the game and are in the owner's QA plan.
- No commit message carries a co-authoring line.

## Left for other items

- Task folders and Discard Last: small leftovers from the code review (filed, low).
- Whether an agent should wait before acting on `complete` (recorded in the spec review comment).

## Verdict

Accepted. This is a new feature, so it waits at qa for the owner.
