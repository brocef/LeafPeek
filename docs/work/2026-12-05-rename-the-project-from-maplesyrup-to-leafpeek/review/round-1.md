---
verdict: accepted
judges: 1
---
# Review round 1: rename to LeafPeek

Reviewed by a read-only `tcw:reviewer` agent, which did not make the change. It ran the commands for criteria 1-5
and 7 itself, and a subset of the tests (13 passed).

## Criteria

1-5 and 7 met. Criterion 6: the full suite after the data folder moved gave 575 passed, 4 skipped, the same as
before. Criterion 8 (the squash) can only be checked after the commit; it does not decide this verdict, and the
closing report records it.

## Findings and what was done

1. Accepted, fixed: "an LeafPeek server" in three places in the server epic's spec, left by replacing "an MSy
   server"; now "a LeafPeek server".
2. Accepted, fixed: this item's spec read "`leafpeek.capabilities/…` → `leafpeek.capabilities/…`"; the old side
   is restored.
3. Accepted, fixed: the examples in `docs/design.md` named their client `syrup`, a play on the old name that no
   pattern caught; now `peek`.
4. Accepted, for the closing report: once the owner renames the project folder, the editable install and `.venv`
   point at the old path and must be redone.
5. Accepted: the implement round was untracked; it goes into the commit.
6. Accepted: the implement round promised a test result it did not give; it now gives it.
