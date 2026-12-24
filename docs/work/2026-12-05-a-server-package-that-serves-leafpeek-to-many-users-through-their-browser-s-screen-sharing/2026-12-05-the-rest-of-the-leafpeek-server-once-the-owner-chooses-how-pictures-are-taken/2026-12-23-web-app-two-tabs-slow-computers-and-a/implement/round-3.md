# Implement round 3

Branch `use-it-here`, worktree `.claude/worktrees/use-it-here`. It answers no rejection, but what a review of round 2 found.

**It joins the two halves of this item:** "Use it here" (round 2), and steps 3 and 4 with the licences, the limits and `main`, from `site-parts` at `c542e04e`.

## How the two sides were joined in `sharing.ts`

| Place | Now |
|---|---|
| `share()` | `#choosing` ends as soon as a window was chosen, and is not cleared a second time later: another chooser can be open by then. `#next` is cleared only by the share that still stands there. A window that is chosen while the page saves for another tab is given back |
| `#make` | Takes `{ plugins, takes }` by name, so the two cannot be mixed up |
| `#hear` | The silence ends with any word of the reader, also one that hands over. A reader that never had the data looks for the other tabs at once, any other one 3 seconds after its failure |
| `#look` | Start stays off while another window waits |
| `again()` | Does nothing while the page saves for another tab |

`store.ts` was in conflict too. It has the text with which `second-copy` joined the same two sides (`550b468e`), so that branch can be merged without a new conflict there.

## What was mended

1. **Another account does not see the last values.** A page that cannot save, and asks what to do for another tab, still draws them. It is now covered after a sleep like any other, until the news have come (`mustBeSeen` in `sharing.ts`, used in both places).
2. **A tab that let go for one that is gone** says: "LeafPeek stopped here to go on in another tab of this browser, but it does not run there now." It does so until it has a reader again.
3. **The words of a tab that could not save** are true whether or not the tab that asked is still there: "Another tab of this browser has asked for LeafPeek, so this one does not read the game any more." and "End it here without saving". Finding out would have needed a new question in the library.

## New tests in the browser, each seen failing

All in `share.test.ts`, "two tabs".

| Test | Failed with |
|---|---|
| The tab that asked is closed right after it | the sentence of mend 2 left out |
| It is closed while the other one cannot save | the words from before |
| Signing out in the moment in which another tab asks, before and right after the page hears of it | a page that leaves without waiting for the save that is under way |
| "End it here without saving" | a button that does nothing for another tab |
| A change less than a second after a save | a reader that lets go without its last save |
| A page that hands over is covered after a sleep | the condition without `handsOver` |

- **The test of signing out does not show** what the worker answers to a second `finish` during its last save: with a worker that answered too early it passed. The library's tests hold only the page's side: a second `finish()` waits for the same answer.
- **Two of them need the other tab to ask within a second after a save.** They check that it did, and fail on a computer that is too slow for it.

## Test results on the Mac

- `npm test` at the root: 834 and 14 passed, with the type checks. In `official-web-app/`: 722 passed, with the type check; `npm run build` passed.
- In the browser: `share.test.ts` 46, `accounts.test.ts` 7, `delete.test.ts` 11, `feedback.test.ts` 4, `pages.test.ts` 30, all passed.
- `test_hold_in_browser.py`, `test_kept_in_browser.py`, `test_store_in_browser.py`, `test_reader_in_browser.py`, `test_built_app.py`, `test_official_web_app_apart.py`: 44 passed, none skipped.
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors.

**Not run:** the full Python suite, the app's database and build tests, its other browser files, and anything on Windows.

## Open

- **Deleting needs `second-copy` first.** On this branch `deleteKept` deletes only the first of the two copies when no reader has the data open, so by reading the code the second one can bring them back. The tests here do not show it. That branch changes it.
- **The capability records** belong to step 5, as the plan says.
