# Implement round 1

Built on Windows, on branch `shared-pictures` (41f44ac6, mended up to 3efb821f). Merged into `main` on 2026-12-24 with 8e8b37ff.

- **A name from a picture counts only where no other item of the open tab has that picture.** 124 groups of items share one; they stand in `leafpeek/tables/shared-icons.json`.
- **The slot under the mouse** gets the name that its description says, in its second picture.
- **A description or a shop's row that names another item** takes a shipped name away. The entry keeps the other name, and the name comes back when the two no longer contradict each other.

## Tests

| | Mac, 3efb821f | Windows, 3efb821f |
|---|---|---|
| Python | 12,977 passed, 158 skipped | 12,637 passed, 482 skipped |
| Timing alone | 141 passed | 139 passed |
| Library, plain, builds, database, containers, browser | all passed | not run there |

## Autonomous decisions

- **The strict rule stays:** an item whose picture another item of the same tab has gets no name from it, also where one of the two is far more common. In the bag Aquamarine and Apple therefore have no name unless the mouse points at them. A wrong name would show a drop that never was. The owner is told, and can change it.
