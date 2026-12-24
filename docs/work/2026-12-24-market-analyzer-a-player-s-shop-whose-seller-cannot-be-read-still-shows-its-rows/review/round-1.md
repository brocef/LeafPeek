---
verdict: accepted
judges: 2
---

# Review round 1

Two independent reviewers in turn, neither of whom built it, and a third who read it together with `unread-parts`.

- **The first** read b930959e. Storing: 250 made-up evenings, all five tables equal `main`'s. Two mends before the merge: a waiting row could take the place of a newer reading, and the prices were headed "Recorded" above "nothing is recorded".
- **The second** read the mends at c4ce3db0: 15,000 random shops, and no page held a row older than one that it had taken in. Nothing to mend.
- **The third** read both changes joined: the sentences agree. Two sentences of the page now say that only shops with a read seller are recorded.

Full runs of both changes joined, 4dbe990b: on the Mac 13,209 Python tests and 141 timing tests passed, and the library, plain, builds, database, containers and browser tests; on Windows 12,869 and 139. After the last mends the whole Python suite and the timing tests ran again on the Mac (25515012). One test failed there, for a collection task whose title was too long, which had come from `main`. That is mended. Merged into `main` with 8aef996c.

Can wait:

- A piece that the player sets in a row of such a shop stands in the next such shop's same slot too, and is lost once the seller reads (`page.py`, `_settle`).
- What is read while a known seller is covered is not kept, as the spec says. A row sold meanwhile is shown unsold, marked as covered.
- If the seller, the title and all rows fail in every second picture, the page changes its form each time.
- "None checked: hover one" stands in an opened item beside such a shop too, where a hover is not kept.
