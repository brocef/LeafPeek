---
verdict: accepted
judges: 1
---

# Review, round 1

**Who reviewed:** the session that led the work. Other agents did the work itself and wrote the records. When the branch without Python was merged on 30 December it had been reviewed; this round looks at the records and at what is true today.

Just now: the repository's tests 71 passed, among them the one that lets no `.py` file come back; `git ls-files` finds none outside of `docs/work`.

## Criteria

- **1, 2, 4:** they were for the time before 0.4.0, which is online since 28 December and was tried by the owner.
- **3: not met at the time, and mended now.** The notes of 0.4.0 did not say what `git pull` does to a clone with version 0.3. `docs/for-developers.md` says it now, and the way back was tried. The owner said on 27 December that nobody used LeafPeek yet, so nobody was surprised.
- **5, 6, 7, 9:** met. The whole runs of 31 December have no failure on a Mac and on Windows, and no Python is on the way.
- **8: met in part.** The tag `last-python` was set up on a Mac from its own list, without the internet, and 384 of its tests passed there; not the whole suite, and not on Windows. That is enough for a version to look things up in.
- **Step C7, a version 0.4.1, was not made.** What it was for comes with 0.5.0.

## Records

The nine records say what is true. The ledger's gate was passed with a reason, since its starting point was taken after the change.
