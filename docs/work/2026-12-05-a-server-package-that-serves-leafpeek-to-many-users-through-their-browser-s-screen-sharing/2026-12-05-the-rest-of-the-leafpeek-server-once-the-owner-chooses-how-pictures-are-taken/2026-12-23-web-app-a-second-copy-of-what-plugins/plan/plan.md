# Plan: a second copy of what plugins keep

After each step the tests pass. `reader/` is `web/library/src/reader/`.

## Steps

1. **The pair, with made-up stores.**
   - Create `reader/pair.ts`: the class `Pair(copies)` with `open()` and `find()`, which give a `Store`. Spec, sections 3 to 5.
   - Change `reader/store.ts`: `count` in `List`, `behind()` in `Store`, the interface `Copy` (`open`, `find`, `remove`). `lost()` is `deleted` only when the database is deleted, not when a newer version of it is opened.
   - Create `web/library/test/reader/pair.test.ts`; move the made-up store out of `keeping.test.ts` into `web/library/test/reader/made-up-store.ts`.
   - Every question at the start has a time limit of 10 seconds, and one file 30, with a timer that a test hands in *(added after the review)*.
   - Proof: criteria 2, 3, 4, 5, 7 and 8 with made-up stores.
2. **A look that brings a copy up.** Change `reader/keeping.ts`, `save()`: it also saves when nothing changed but `behind()` is true. Proof: a new test in `keeping.test.ts`.
3. **Where the copies lie.** Change `reader/store.ts`: `copiesOf(part)`, with the bucket held for as long as the worker lives. Change `reader/worker.ts` to use the pair. Proof: `npm test`.
4. **The kill test's second form.** Change `tests/test_store_in_browser.py` and `tests/reader_page/store-worker.js`: 100 kills with both copies. Proof: criterion 1; it fails when only the first copy is used.
5. **The whole reader.** Change `tests/reader_page/kept.js`, `tests/test_kept_in_browser.py` and `official-web-app/test/browser/share.test.ts`: whatever harms or deletes the data does so in both copies, and one copy alone that is gone is made good. Proof: criteria 5 to 9.
6. **After the version with one copy had gone online** *(added)*: lists without a count (`reader/pair.ts`, `tests/reader_page/one-copy.js`), and the deletion of both copies (`keptParts` and `deleteKept` in `reader/store.ts`, the time limit in `reader/silent.ts`, `web/library/test/reader/deleting.test.ts`, `tests/reader_page/deleting.js`, `official-web-app/test/browser/delete.test.ts`). What a page of that version deletes: `Pair.open` with `marked`, the question in `reader/messages.ts`, `worker.ts` and `reader.ts`, `official-web-app/app/(player)/mark-of-data.ts` and `sharing.ts`. Proof: criteria 9 to 11.
7. **The built files:** `npm run build:app`. Proof: `tests/test_built_app.py`.

## Documentation Sync

- `docs/compatibility.md` **[Compatibility]**: browsers without storage buckets have one copy.
- `docs/design.md` 12.5 **[Design-Decision]**: the second copy, why buckets, when a save is done, deleted or damaged.
- `docs/displays.md` **[Public-Display-API]**: "Keeping a player's data".
- `docs/release-notes/upcoming/2026-12-22-plugins-data-saved-in-the-browser-one.md` belongs to the saving, so this item writes a file of its own **[User-Visible]**, if that note says that a crash can lose everything.
- `docs/capabilities/official-web-app/kept-between-visits`: the description and the gap.
- The saving's spec, the table "What was built differently" at its beginning.
- No other entry's trigger fires.

## Verification

The tests cannot check Edge on this Mac: the kill test has to run on the Windows PC. The browser's own page for clearing data is in the QA plan.
