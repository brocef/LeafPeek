# Review of the spec and plan, round 2 (22 December 2026)

By Codex, which read and tried nothing. It found one thing that blocks. All seven findings were accepted; findings 1 and 2 were solved together and tried.

| # | Finding | Decision | Change |
|---|---|---|---|
| 1 | **Blocks.** A start that loses its Postgres lock right after checking it can still remove another start's version | a lock on the volume itself | Spec 6: one lock, from before the first file to after the last, on a file in the volume. The reader's lock in Postgres is gone |
| 2 | A damaged version cannot be renamed over, since its folder is not empty | never a moment without the files | Spec 6: file by file; each is copied, compared and renamed over the old one. New versions come the same way, so there is one way for all |
| 3 | Ann signs out and in again: her old page is closed with 4401 | the page may leave | Criterion 4(c): she ends on her own page again, by way of `/sign-in` |
| 4 | Criterion 6 forbids the cookie that a renewal sets | the session's cookie is excepted | Criterion 6 |
| 5 | "Within 5 seconds" cannot hold without a connection | only for a connected page | Criterion 5, the table in spec 3, and plan, step 2: both cases are tested |
| 6 | The plan does not refresh the app's copy of the library | accepted | Plan, step 1: `npm run library`. Before each merge: the project's Python tests |
| 7 | A late answer to Ann's renewal or sign-out can replace or clear Bob's new cookie | a change of its own, since it is so today | Spec 3 names it as not promised |

**What the trials of findings 1 and 2 showed** (`fix/` in the trials' folder)

- **Node has no file lock of its own, but it has SQLite,** whose exclusive lock on an empty file ends with the process. Tried on the Mac and in the image's Node 24.24, there without a warning. The program `flock` is in the image too, but not on a Mac or on Windows, where the tests run as well.
- **A start was stopped at each of 41 steps:** ended by force, or held while its connections to Postgres were ended and another version started. No reader missed a file that it should find. Without the lock, the same trial failed at most steps.
- **Between two containers** the lock holds as well, and `docker kill` frees it.
- **Found while writing them,** by reasoning and not by a trial: the time of a version's folder cannot say when it started, since repairing or removing a file in it changes the time. After a removal that was cut off, the old version would have counted as the newest. So a file names the two that started last.
