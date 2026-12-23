# Round 5: three findings of the review of 9ace30aa

Same branch and worktree, `reader-files-2`. Paths are in `official-web-app/`. It answers the code review of 9ace30aa, which is no review round of this item.

## What was done

1. **A full disk stayed full after the start that failed** (`container/reader.ts`, `makeRoom`).
   - A start that finds no room now also removes the version that it brought, unless `.started` names it.
   - When `.started` names two versions, every other one goes too. Docker tries a failed start again, and a stop in the middle of that leaves a part of the version, which would block the next update.
   - When `.started` names fewer than two or cannot be read, a version that was there before stays, since an open page may use it.
   - No two versions share a file: each has a folder of its own, with copies.
2. **A power cut could leave a damaged file under its name.** Each copy is now written through to the disk before it is renamed, and the folders before the version counts as started. Windows cannot flush a
   folder, so that part is left out there.
3. **The function and the proxy differed twice** (`shared/reader-files.ts`). Any error while looking for a file is now a 404, and the ending of a name is read without regard to capitals, both as Caddy does it.

## What the flush costs

100 made-up files, 54 MB together, brought into an empty volume, six times each:

| Where | Before | Now | The same version again |
|---|---|---|---|
| Docker on the Mac, in a Docker volume | 24 to 32 ms | 62 to 94 ms | 10 to 18 ms |
| The Mac itself | 45 to 55 ms | 420 to 457 ms | 11 to 18 ms |

A rented server's disk was not measured, and can be slower.

## Tests

| What | Result |
|---|---|
| `npm test` | 349 passed |
| `npm run test:full` | 1, 359 and 36 passed (build, database, browser) |
| `npm run test:container` | 58 passed |

Not run: anything on Windows, and the full Python tests.

**Seen failing before the change**

- **1:** four tests in `test/plain/keep-reader.test.ts`, and `test/container/full-disk.test.ts` on a real full disk of 6 MB. That one now also starts a smaller update after the one that failed.
- **2:** the test of the order in `test/plain/keep-reader.test.ts`. It shows the order of the calls; no power was cut.
- **3:** three tests in `test/plain/reader-files.test.ts`. The comparison with the real proxy has the same names now.
- **Passed at once:** that nothing of a version that has started is removed. It failed when the look at `.started` was taken out.

## What the plan and spec got wrong

- The spec's table said that a full disk needs only a sentence, and that the next start repairs what a power cut damaged. Both rows and step 2 of section 6 are corrected, and `docs/design.md` with them.

No capability, term, package or migration changed.

## Left for an item of its own

- **A version counts as started before its programs have come up.** When A runs, B is started and its programs never come up, and then C is started directly, C removes A, whose pages may still be open.
- **While the disk has no room, Docker starts the server again and again.** Each try fills the disk for a moment before it makes room again. Asking for the free room first would avoid that.
