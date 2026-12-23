# Plan: players can report a problem or suggest an improvement

Paths are in `official-web-app/` unless another folder is named. After each step `npm test` passes, and the tests named there. Each new test is seen failing once without what it tests.

## Steps

**Step 1: the details, without any page or server.** This is the part that keeps names in, so it comes first and alone.

- **New `shared/feedback.ts`:** `KINDS`, `STATES`, `LIMITS`; `detailsOf(from)`, which picks the fields of the spec's section 2 out of `{ versions, browser, stage, trouble, view, look, lines }`; `readDetails(unknown)`, the same picking over details that arrived;
  both use one list of fields with a check for each, so they cannot differ. `readWords(text)` trims, counts code points and refuses control characters.
- It imports nothing of Node or of the page, so both sides can use it.
- **Jobs:** `JOBS` is copied from `leafpeek/builtin/status_bar.py`. A plain test reads that file's tuple and compares, so a new job cannot be forgotten.
- **New `test/plain/feedback.test.ts`:** criteria 3 (made-up part), 4 and 5 (the function), and that `readDetails(detailsOf(x))` is `detailsOf(x)`. The largest details that the list allows stay below 8,000 bytes.

**Step 2: the table and what is asked of it**

- **New `database/migrations/0004-feedback.sql`,** or the next free number at that time; `NUMBER` in `shared/database.ts`.
- **New `shared/feedback-store.ts`,** apart from step 1's file since the page must not take in `pg`: `saveFeedback`, `feedbackOf(account)`, `deleteFeedbackOf(account)`, `listFeedback`, `setState`. `saveFeedback` looks at the account's count first, then in one transaction takes the lock,
  counts again, and inserts with `on conflict (id) do nothing`; a row that is there already counts as saved when it is the same account's, whatever the limit says.
- **New `test/database/feedback-store.test.ts`:** criteria 6, 7, 12, and 11's rights. The times are set in the rows, not waited for.
- **Changed `test/database/supabase-postgres.test.ts`:** the app's user can do all of it there (criterion 11). `whatIsOpen` covers the new table by itself.

**Step 3: the two addresses**

- **`app/form.ts`:** `readForm(request, longest = 1000)`. The other forms keep their 1,000 bytes. `test/plain/form.test.ts` gets the larger limit, also without a stated length.
- **New `app/feedback/route.ts` and `app/feedback/mine/route.ts`,** both through one function in `app/feedback/answer.ts`: origin, form, sign-in, account, in this order, as `app/sign-out/answer.ts` does.
- 60,000 bytes hold the worst case: 2,000 letters of 12 bytes each in a form, and 8,000 bytes of details at three times their size. It is below the 100,000 of `app/only-ours.ts`, which stays.
- **New `test/database/feedback.test.ts`** with the built app: criteria 5, 8, 9 (the list), 10 (the answers) and 14.

**Step 4: the page and the profile**

- **`app/(player)/pages.ts`:** `#/feedback`. **New `Feedback.tsx`** (the page), **`feedback-words.ts`** (its sentences, and the states' names) and **`send-feedback.ts`** (the two requests, with a limit of 30 seconds, without React).
- **`sharing.ts`:** `forFeedback()` gives stage, trouble, view, look and lines of the last reader. It takes the view from the reader itself, since the pages get none before Start.
- **`Shell.tsx`:** the link at the foot; it holds the words, the kind and the id, so that they outlive a change of the page. A new id is made after a send that worked.
- **`Profile.tsx`:** the card "What you sent". **`app/site.css`:** the form's few rules, with the look's names alone.
- **`test/plain/pages.test.ts`,** and new tests of `send-feedback.ts` and `forFeedback()`.
- **New `test/browser/feedback.test.ts`:** criteria 1, 2, 3 (real reader) and 10. It is a file of its own, so that it runs beside `share.test.ts`. The helpers it shares with that file move to `test/browser/pages.ts`.
- **`share.test.ts`** is changed only for the moved helpers. Its criterion that no body goes out stays, since it sends no feedback.

`Profile.tsx`, `Shell.tsx` and `sharing.ts` are changed on `keep-in-browser` too. This step begins when that branch is in `main`, or on top of it.

**Step 5: the command**

- **`scripts/site.ts`** and new **`scripts/site/feedback.ts`:** the four forms of the spec's section 5. The address of the database comes from `readFile()` in `scripts/site/tools.ts`, and the connection from `optionsFor`.
- It takes the database's address and the place to write to as arguments, as `deploy` takes its helpers, so a test can use a database of its own.
- **New `test/database/feedback-command.test.ts`:** criterion 13.
- **By hand, by the operator only:** the first run against the real database.

**Step 6: documents, records, full run.** See below. Then `npm run test:full`, `tcw validate`, and an independent review with most care for step 1, the limits, and what a stranger can send.

## Documentation Sync

| Document | Change |
|---|---|
| `docs/design.md` of the app | New section "Feedback": the list of fields and why nothing is searched for names, no foreign key, the limits, the id made by the page. "The pages": the second page of our own |
| `docs/official-site.md` | The command, what its output is, that it is a stranger's text, and that none of it is committed |
| `README.md` of the app | What the page sends; the `psql` line for whoever hosts a copy |
| `docs/release-notes/upcoming/<this item's folder>.md` [User-Visible] | For players of the site |
| `docs/capabilities/`, `docs/taxonomy/` | As `capabilities.yaml` declares |
| `docs/design.md`, 14.5 [Design-Decision] | One line: what leaves a player's computer with feedback, and that names cannot |

**Not fired:** the repository's `README.md` (nothing of the site stands there that this changes), `docs/displays.md` and `docs/plugins.md` (no message and no interface changes), `docs/compatibility.md` (no reader changes), `AGENTS.md` and `CONTRIBUTING.md` (no new guard or command for contributors).

## Dependencies

- **`keep-in-browser`** (`2026-12-22-plugins-data-saved-in-the-browser-one`): step 4 changes the same files. A blocker of this item. Steps 1 to 3 and 5 need nothing of it.
- **Deleting an account** needs `deleteFeedbackOf` once both are there. Whichever is merged second adds the call, and its test.
- **The limits' item** may change the numbers.

## Verification: what tests cannot check

- **Whether the details are enough to find a real fault:** the owner sends one of their own while playing, and we try to find the cause with it alone.
- **The real database:** the operator's first `npm run site -- feedback` after the version is live.
- **Whether players understand the page:** the QA plan.
