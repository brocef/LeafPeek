# Implement round 2

The work is on branch `worktree-agent-af87e37435c515553`, in the worktree `.claude/worktrees/agent-af87e37435c515553`.
Merging it into main is left to whoever moves the item on.

## Rejections answered

`review/round-1.md`: its one accepted finding, that the "read at each request" tests make one request and so cannot catch a
cache.

## What was done

1. **The two tests now ask twice.** `test_the_look_is_read_at_each_request` in `tests/test_browser_check.py` and in
   `tests/test_browser_share.py` replace the look's reader with one that returns `/* first */`, request `/look.css` and check
   that answer, then replace it with one that returns `/* changed */`, request again and check the second answer.
2. **Seen to fail.** The servers already read the look at each request, so to see the tests red I changed both routes for a
   moment to keep their first answer (`_KEPT.setdefault("css", look.text("look.css"))`). Both tests failed. With the files put
   back as they were (copied back from the scratchpad; `git status` then showed only the two test files changed), both pass.
3. No code changed this round: the routes were already right. No document changes either; nothing a player or plugin author
   sees is different from round 1.

## Test result

Run just now from the worktree with the main tree's `.venv/bin/pytest`: 4189 passed, 112 skipped, exit 0 (the same count as
round 1: the two tests were changed, not added). `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors, 0
warnings, 0 unresolved.

## What the plan or spec got wrong

The plan's test for criterion 3 made one request after replacing the reader. One request cannot tell reading at each request
from keeping the first answer; the test needs two, with a change between them. Nothing else.

## Records

No capability or taxonomy record changed. `capabilities.yaml` still declares empty lists, as the spec says.
