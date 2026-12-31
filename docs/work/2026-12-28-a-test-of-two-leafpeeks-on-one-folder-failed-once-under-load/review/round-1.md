---
verdict: accepted
judges: 1
---

# Review, round 1

Reviewed by the orchestrator, who did not write the code, and by Codex, reading alone. Judged on `main` after the merge (466273ca7), with 5de596437, which came after the implement round.

## Checks run for this round

On the owner's Mac, on 466273ca7: tests of `leafpeek` 134 passed and 1 left out, of `dev` 269 passed, none failed. `check-rules`, `cargo fmt --all --check` and `tcw validate` are clean.

On the branch before: `cargo dev test` on the Mac 1,637 passed and 20 left out (86095b820, with main joined), on Windows 1,608 passed and 18 left out (c263d6fd2). None failed.

## Criteria

| Criterion | Result | Evidence |
|---|---|---|
| 1, no failure in 2,800 runs, and some starts refused | met | The author's trial. It was not repeated here: it takes temporary tests. The code tries again only after LeafPeek's own sentence |
| 2, a lock that is never let go of fails the test | met | `when` ends after 60 seconds with "the folder is still held". The author planted the fault |
| 3, another early end fails with its errors | met | `run.rs`: the errors are compared with the one sentence, so any others are shown |
| 4, the two tests in `players_files.rs` | met | Both take `settings.lock`, which nothing has opened there before; `LOCKS` names it. The trial of 1,000 runs is the author's |
| 5, `cargo dev test` passes | met | above |

## What Codex found

- **A refused start was not waited for,** so it could have ended wrongly without notice. Mended in 5de596437: it has to end with 1.
- **The joins have no limit.** Not so: `join` in `rust/leafpeek/tests/common/mod.rs` fails after 60 seconds.

## Records

`capabilities.yaml` is empty, and rightly: only tests change.

The branch also held two other changes, which belong to no criterion here: more ways to send input on a Mac are forbidden by `check-rules` (4e31b1108), and the folders of the market's tests are removed after their database is closed (c263d6fd2). Both were read and found right.
