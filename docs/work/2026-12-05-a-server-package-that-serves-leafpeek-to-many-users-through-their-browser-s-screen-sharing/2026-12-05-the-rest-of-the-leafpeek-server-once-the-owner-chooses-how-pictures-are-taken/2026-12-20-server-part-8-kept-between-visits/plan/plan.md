# Plan: deleting the account, and the data in this browser

Paths are in `official-web-app/`, unless they begin with `web/`, `docs/` or `tests/`. No package is added, and no migration. Every new test is seen failing first.

- **It goes online together with part 1 of the notice,** which names the button. Steps 2 and 3 are built on the notice's branch and need nothing else. Steps 1, 4 and 5 start from a `main` with "saving", which is a blocker.
- After each step `npm test` passes, at the root too after step 1; `npm run test:full` after steps 3 and 5; `npm run test:container` after step 2.
- **No button is shown before step 4,** so each step can be merged by itself.

## Step 1: the library can delete what it kept (criteria 6, 8 in part)

- **`web/library/src/reader/store.ts`:** `keptParts(browsers)`: from `indexedDB.databases()`, the names that begin with `leafpeek:`; for each the size out of its list, through `findStore`, which makes none. `deleteKept(part, browsers)`: `deleteDatabase`, settled at `onsuccess`. Built without `onBlocked`: the page looks at the clock (`delete-part.ts`).
- **`web/library/src/reader/index.ts`:** exports both. Then `npm run build`, `npm run build:app`, and commit what they write.
- **Tests:** `web/library/test/reader/keeping.test.ts`: that a last save after a deletion is null is there already; new is that nothing is written. `tests/test_store_in_browser.py`, with `tests/reader_page/`: a worker that saves without a pause while the page deletes: the deletion settles, and the database is not there 5 saves later; a worker in an endless loop: `onBlocked`, and settled once the worker is ended.

## Step 2: Docker's key (criterion 9)

- **`container/start.ts`:** when `LEAFPEEK_SECRET` is there, it makes `SUPABASE_SECRET_KEY`: header and claims (`role: "service_role"`, an end in 2100, as in `.env.development`) signed with HMAC-SHA256 by `node:crypto`. It takes `LEAFPEEK_SECRET` out of the environment that Next.js gets.
- **`compose.app.yaml`:** the server gets `LEAFPEEK_SECRET`; `not-used-in-docker` stays in the block that the service `settings` gets too, since `readSettings` refuses a missing key there. `container/start.ts` writes the real key over it before anything reads the settings.
- **Tests:** `test/plain/key.test.ts` (new): the key's signature and claims. `test/database/sign-in-program.test.ts`: a key made with the secret of `compose.dev.yaml` opens the administrator's address. `test/container/compose.test.ts`: the server's process has no `LEAFPEEK_SECRET`, and no log holds either.

## Step 3: the server deletes (criteria 1 to 4, 9)

- **`shared/sign-in.ts`:** `deleteAccount(request, asked)` gives `{ status, cookies }`, by the table of the spec's section 3: whose cookie it is, with `user_not_found` as done already, the comparison, `auth.admin.deleteUser` within the request's time (`inTime`), `forget()`. It never throws. Its log line holds the error's code alone.
- **`app/delete-account/route.ts`** (new): `POST`, with `isOurOrigin` and `readForm`, as `app/sign-out/answer.ts`.
- **Tests:** `test/database/delete-account.test.ts` (new):
  - after it, a search through **every** table of `public` and `auth` for the account's id, the Discord id and both names finds nothing; the search is first seen finding them;
  - two browsers, the second sign-in of the same player, A's cookie with B's number, each refusal of criterion 3;
  - twice in the same moment: both answer 204 or 401, and nothing else is touched;
  - Supabase that refuses, answers 500, never answers, and one that deletes and then cuts the connection (a small proxy before it, as in `supabase-away.test.ts`).

## Step 4: the profile (criteria 1, 4, 5, 6, 8, 10)

- **`app/(player)/deleting.ts`** (new): the way as a state without React, as `sharing.ts`: `asking`, `at the site`, `in this browser`, `blocked`, `failed`, `done`. What it needs is given to it: the request, `deleteKept`, the mark, the reader's end, the tabs, the clock.
- **`app/(player)/sharing.ts`:** `drop()`: ends share and reader without a last save.
- **`app/(player)/follow-news.ts`:** a pause and a going on. While it is not known whether the account is gone, the page does not follow the news. A 401 after a press without a clear answer means "we could not find out", never "nothing was deleted". When another tab signs in or out, the page gives up a request that is still under way.
- **`app/(player)/mark-of-data.ts`:** `takeMark(part)`, and `marks()` for step 5.
- **`app/(player)/YourData.tsx`** (new), used by `Profile.tsx`: both buttons and their questions; the texts in **`deleting-words.ts`** (new). The focus goes to "Keep my account"; Escape closes.
- **`shared/problems.ts`, `app/sign-in/page.tsx`:** the sentences "done" (not a warning) and "did not hear".
- **Tests:** `test/plain/deleting.test.ts` (new): every row of the spec's section 5, and that the server is asked before anything in the browser goes. `test/browser/delete.test.ts` (new): criteria 1, 4, 5, 6, 8 and 10 with a real reader, a second tab that reads, and one that waits for the lock.

## Step 5: the section on the privacy page, and its words (criteria 7, 8)

- **`app/privacy/DataHere.tsx`** (new, runs in the browser): how many players and MB, the button, the question. Parts come from `keptParts()` and `marks()`.
- **`app/privacy/Notice.tsx`:** the passages for "saving" of `notice.md` take the place of the others. The account number stays in the profile.
- **Tests:** `test/browser/delete.test.ts`: signed out with one and with two players' data; a page closed after the server's answer; a browser with nothing. `test/plain/kept.test.ts` gets the new files.

## Step 6: Documentation Sync

- **`docs/design.md`:** a section "Deleting": the order, why no lock, who may delete what, the rule for later tables. "Not there yet" loses its line. **`docs/official-site.md`:** the audit log in the database stays off, and why; a backup that is put back brings deleted accounts back.
- **The repository's `docs/displays.md`** [Public-Display-API]: `keptParts` and `deleteKept`. **`docs/design.md`** [Design-Decision], 12.5: a deleted store is no failed save.
- **`docs/release-notes/upcoming/2026-12-20-server-part-8-kept-between-visits.md`** [User-Visible], under "New".
- **Capabilities,** by the skill `tcw:capabilities-create`: those of `capabilities.yaml`, and `official-web-app/kept-between-visits`. The term `account`: that it can be deleted.

# Verification

- **On the real site, once, before it is announced:** the QA plan, step 1. It settles the spec's one assumption about Supabase's key.
- **Not checked by tests:** what Supabase's own version does if it differs from 2.200.0, and logs.
- Root `npm test`, `npm test`, `npm run test:full`, `npm run test:container`, `tests/test_store_in_browser.py`, `tests/test_kept_in_browser.py`, `tests/test_built_app.py`, `check-rules`, `tcw validate`; the same on the Windows PC.
