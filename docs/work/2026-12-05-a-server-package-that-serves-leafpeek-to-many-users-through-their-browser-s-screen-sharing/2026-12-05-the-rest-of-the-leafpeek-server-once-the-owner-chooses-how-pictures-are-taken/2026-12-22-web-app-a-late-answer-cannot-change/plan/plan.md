# Plan: a late answer cannot change another account's cookie

For the spec of 2026-12-23. "App" is `official-web-app/`. The tests pass after each step.

| | Step | Files (App) | Proved by |
|---|---|---|---|
| 1 | **The names, alone.** A new file without Supabase: which cookies of a request count, how the library's names and the browser's are translated, and which ones are left over | new `shared/names-of-cookies.ts`; new `test/plain/names-of-cookies.test.ts` | 7, 11, and the translation there and back, for one cookie and for several |
| 2 | **`open` uses them.** `finishSignIn` and `signInByName` begin a new sign-in; `renew`, `signOut` and `deleteAccount` keep to the one that counts; `renew` clears what is left over and hands on only what counts. The test visitor learns the new names | `shared/sign-in.ts`; `test/visitor.ts`; `test/plain/sign-in.test.ts`, `part.test.ts`; `test/database/sign-in.test.ts`, `news.test.ts`, `attack.test.ts`, `delete-account.test.ts`, `name-sign-in.test.ts` | 3, 5, 6, 8, 9, 10 |
| 3 | **Answers that are held back,** in a real browser | `test/browser/accounts.test.ts`, `delete.test.ts`, `pages.test.ts` (the names of cookies) | 1, 2, 4 |
| 4 | **What the player reads, and the records** | `app/privacy/Notice.tsx`; `test/database/privacy.test.ts`; the documents below | 12 |

## What each step needs to know

**Step 1**

- `readCookies(request: Headers)` gives `{ now, library, left }`: the text that counts or null, the library's cookies under the library's names, and the names that are left over.
- A name of a sign-in is `__Host-leafpeek-in1-<32 characters>`, alone or with `.<number>`. The number stands in one constant, and a sentence beside it says when it is raised. The old one is `__Host-leafpeek`, alone or with `.<number>`. The library's names for an attempt end in `-code-verifier`, and are passed on as they are.
- Without `now` the old name counts, and all `-in…-` names are left over. With it, all others are. `-now` and `-in` with another number are always left over.
- `outward(name, text)` gives the browser's name for a library's name. With the text null it stays the same.

**Step 2**

- `open(request, isNew = false)`. When it is new, it takes `randomBytes(16).toString("hex")`, and the library does not see the sign-in that was there. `cookies()` then begins with `-now`, and ends with the clearing of all sign-ins that the request brought.
  Both are given out only when the sign-in ended well: `finishSignIn` and `signInByName` ask for them with the good answer alone.
- `forget()` goes over the names of this sign-in alone, and only when it could be read whole. The library reads a sign-in in pieces that do not fit together as none, so `open` can ask it.
- **Removals of `…-code-verifier` are passed on only by the end of a sign-in that went well,** which clears all three forms by their names. `finishSignIn` also passes on the library's removal of a used attempt when it fails, as now.
- `renew` writes the request's `cookie` header with the browser's names, since the page behind it reads them again with `open`: `-now` and the cookies that count. It leaves out what is left over.
- `-now` gets the same marks as the others, and 400 days.
- **Criterion 9 is measured first,** with the longest name and picture address that Discord allows. If two sign-ins are larger than 12 KB, stop and tell the orchestrator.
- **The old names** are tried with cookies that the test writes itself, so that the test stays when the code of today is gone.
- Tests that expect no cookie at all after a sign-out expect `-now` alone from then on. That is the change of section 4, and no other expectation is loosened.

**Step 3**

- Ann's page must not give up what is held back, or the test proves nothing. So the held request is one that no page can give up: a page that is loaded (`GET /`), or a form that was sent. For `POST /news` and the deletion the test sends it by itself, with `fetch` in a page that follows no news (`/privacy`).
- Bob signs in with `bobSignsInQuietly` (`accounts.test.ts:105`). Else Ann's page hears of him and leaves, which cancels a held "Sign out" too.
- Playwright's `context.request` shares the browser's cookies, but is not the browser: use it only to look.
- Criterion 1 is tried against the code before step 2 too, and must fail there, for each of its five answers. Write that down in the round's notes.
- No fixed waits: `front.holds` gives a promise when the answer is ready, as in `accounts.test.ts:166`.

## Documentation Sync

| Document | Change |
|---|---|
| App: `docs/official-site.md` | where it speaks of `vercel rollback`: raise the number of the names before going forward again |
| App: `docs/design.md` | "Signing in": the cookies and `-now`, 400 days. "Not promised" and "The news": the sentences about a late answer go. "Deleting an account": what is left |
| `docs/release-notes/upcoming/2026-12-22-web-app-a-late-answer-cannot-change.md` [User-Visible] | Fixed: a slow renewal, sign-out or deletion for the player before cannot change a newer sign-in. No more than that is promised (goal 1). Changed: 400 days from signing in |
| `docs/capabilities/official-web-app/sign-in/description.md` | as the spec's table says, by the skill `tcw:capabilities-create` |

**Not fired:** `README.md`, `docs/displays.md`, `docs/design.md` of the repository, `docs/compatibility.md`, `CONTRIBUTING.md`, `AGENTS.md`: nothing of the library, the commands or the ways of working changes.

## Verification: what tests cannot check

- **The site itself,** after it is online: the owner signs out and in again, by the QA plan. Nothing is held back there.
- **Vercel's own limit for the size of headers:** to be looked up in its documentation in step 2, and written beside criterion 9.
