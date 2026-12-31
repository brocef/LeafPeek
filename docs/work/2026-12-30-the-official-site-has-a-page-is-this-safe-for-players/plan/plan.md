# Plan: the official site has a page "Is this safe?" for players

One branch and one merge. All paths without a folder in front lie in `official-web-app/`. Nothing in `rust/` or `web/` changes.

**It begins after steps 8 to 13 of the browser-only item are in `main`,** since the text on the overlay is only true then. The owner has read the text in the spec before that. If they changed it, the spec is changed first.

## Steps

### 1. The page

- **New: `app/safe/words.tsx`.** The text of the spec's "The whole text", as parts with a title and a body. Its head says that each sentence needs something that shows it, and names the spec.
- **New: `app/safe/page.tsx`.** After `app/licences/page.tsx`: `connection()`, then `notFound()` unless the address is `SITE`, then `TextPage` with one `Card` for each part. The title is "Is this safe? · LeafPeek".
- **`proxy.ts`:** `/safe` among `NOT_RENEWED`.
- **Tests:**
  - `test/database/privacy.test.ts`: criteria 1, 2, 3 and 5. The cases there that go through several pages run on a copy, where `/safe` is 404, so it gets cases of its own on a server with `LEAFPEEK_ADDRESS` set to `SITE`. The whole text stands in the test a second time, word for word: whoever changes a sentence then meets the sentence that says to look for what shows it. `/safe` also joins the pages at whose end the text for programs stands.
  - `test/plain/policy.test.ts`: `/safe` in the list of addresses that renew nothing.
  - `test/database/attack.test.ts`: `/safe` in `ROUTES`.
  - `test/browser/official.test.ts`: `/safe` in the list of pages, and criterion 8: no rule of the policy is broken, and at 390 pixels nothing is wider than the window.
- **Proof:** these tests. Planted faults: the page drawn on a copy too; `/safe` left out of `NOT_RENEWED`; "approved" written into the text.

### 2. The links

- **`app/sign-in/page.tsx`:** in the foot, after the sentence on the Privacy Policy, and only on the official site.
- **`app/(player)/Profile.tsx`:** below the Privacy Policy, only on the official site. `Shell.tsx` hands `official` on to it.
- **Tests:** criterion 4 and the second half of 3 in `test/database/privacy.test.ts` for the sign-in page, and in `test/browser/official.test.ts` for the profile. In `test/browser/pages.test.ts`, which looks at a copy, that the profile has no such link.
- **Proof:** these tests. Planted fault: the link shown on a copy.

### 3. Keeping it true

- **`test/plain/kept.test.ts`, `test/database/kept.test.ts`:** the sentence `LOOK` names `app/safe/words.tsx` beside the Privacy Policy.
- **New: `test/plain/safe.test.ts`.** Criterion 6: no field for a password in `app/` and in `node_modules/@leafpeek/web/dist/`. It is tried on a made-up line too, which it has to find.
- **A comment** on `2026-12-29-players-load-plugins-from-files-on-the-official-site`: its texts include the last part of this page.
- **Proof:** the tests, and the comment in that item.

### 4. Documentation Sync

| Document | What |
|---|---|
| `docs/design.md` (the site's) | a short part "Is this safe?" after "The Terms of Service": why it exists, that it is only on the official site, and that programs are still not asked in |
| `../docs/privacy.md` [Privacy] | nothing is read, kept or sent anew. Only a link to the page, in "In the official web app" |
| `../README.md` [Public-API], [Screenshots] | a link beside the Disclaimer. The picture of the sign-in page shows the new link: `npm run pictures`, look at it, and its description in the README names the link too |
| `../docs/release-notes/upcoming/2026-12-30-the-official-site-has-a-page-is-this-safe-for-players.md` [User-Visible] | under "New" |
| `../docs/capabilities/` | `official-web-app/is-it-safe`, new; `official-web-app/profile`; by the `capabilities-create` skill |
| Not touched | `app/terms/`, `app/privacy/`, `app/programs.ts` |

### 5. Every sentence once more

- Go through the spec's table "What shows each sentence" line by line on the finished branch. Open each file and test that it names, correct the lines that have moved, and take away each "not yet" that is now shown.
- **For chat and logins no test exists:** search `../rust/reader/src/` for a reader of the chat, and look through every field in which a player can type.
- **A sentence that nothing shows** is taken out or changed, and the owner is told.
- The result is written as a comment on the item.
- **It is done a second time before the page goes online,** against the finished overlay that is given out, with the version's number that the page names.
- **Proof:** the two comments, each with the commit it was made at.

## Every criterion

| Criterion | Step |
|---|---|
| 1, 2, 5, 8 | 1 |
| 3 | 1 and 2 |
| 4 | 2 |
| 6 | 3 |
| 7 | before the merge: `git diff --stat main -- official-web-app/app/terms official-web-app/app/privacy official-web-app/app/programs.ts`, and the tests of both files |
| 9 | 5 |

## Verification

- **At the end, once:** `npm test` and `npm run test:full` in `official-web-app/`, `cargo dev test dev` in `../rust/` (its test that the library does not name the app), and `tcw validate`.
- **By the owner:** the text, and the QA plan's scenarios.
- **By the owner's specialist,** before it goes online: the page beside the Terms and the Privacy Policy.
- **Going online:** the spec's four conditions, "When it may go online". The branch may be merged before them only if the site is not brought online from `main` until they are met. Otherwise it waits.
- **No test can show** that a sentence is true in every case. Step 5 is a person's or an agent's look at it.
