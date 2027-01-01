# Implement, round 1

Branch `older-whole-copy`, worktree `.claude/worktrees/older-whole-copy`. All six steps of the plan, and what two reviews of the code brought.

## What was done

1. **The repair from memory** (84cc8af24): a file that the good copy cannot give comes whole out of LeafPeek's folder with the next save, so one file no longer keeps the second copy old.
2. **The reader tells and takes** (04853567a): `keeping.other` says what is known of the other copy, and the answer `the older copy` takes an older one whole. The choice holds until a save has been made.
3. **The words and the small page** (7930b5235), **the official site** (9523de3e6), **real browsers** (74fb3a961), **documents and both records** (78d5fb57d). b30967e9d and 4b2358d2f: two more tests, and a sentence that promised too much.
4. **After the reviews of the code** (bbc74c69f):
   - The older copy is offered also when a file of the newest fails only at its second reading.
   - A reading that fails is tried once more, at once. Before, one failed reading counted as damage, and the save before could take the place of a whole newest copy without a question. That was so before this item too.

## Tests

On bbc74c69f, 1 January 2027:

| | Mac | Windows |
|---|---|---|
| Rust | 1,984 passed, on 4b2358d2f; no Rust has changed since | `repository` 71 |
| npm, the library | 1,939 | 1,939 |
| Browser suite | 200, 2 left out | 181, 21 left out |
| The site, near tests | 1,203 | 1,192 |
| The site, `test:full` | 139, 622, and 171 of 172 in the browser | not run, no Docker |

- **The one that failed** is about deleting an account (`delete.test.ts`) and touches nothing of this item. The answer to the press and the news can both send the page to the same address, and Playwright's `waitForURL` fails when the second cuts off the first. The player arrives either way. The test now waits for the address.
- **After that failure** `test:full` did not reach its last part, `dev`. It was run by itself afterwards; the review round has its result.
- **Runs by chance** with made-up copies: 31,261 before the last change and 103,150 after it. None broke a rule. What was lost without a word in those with failing readings was sorted case by case: each needs two faults at once, or the same file to fail twice in a row.

## What the plan or the spec got wrong

- The first spec did not see that a second copy that fails to open once is overwritten after two faults. The page now warns of it (`did not open`).
- It did not ask what one failed reading does. Criteria 16 and 17 came with the last change.
- The sentence "nothing in the older copy is damaged" promised more than is known.

## Records

`apps/reader-in-browser` and `official-web-app/kept-between-visits`, as declared.

## Left out

- Two items were filed: both copies damaged in different files, and a copy that was taken because the newest was gone.
- **The very save before still takes the place of a damaged newest copy without a question,** as the spec says. What changed in that last save is lost then.
- Codex: the made-up store's `save()` succeeds on a closed connection (`web/library/test/reader/made-up-store.ts:53`), and the name "fails twice counts as lost" (`pair.test.ts:1028`) says more than the test looks at. Both are about tests alone and go with the next change there.
