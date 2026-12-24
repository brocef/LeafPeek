# Plan: players can report a problem or suggest an improvement

Paths are in `official-web-app/` unless another folder is named. After each step `npm test` passes, and the tests named there. Each new test is seen failing once without what it tests.

## Steps

**Step 1: the details, without any page or server.** This is the part that keeps names in, so it comes first and alone.

- **New `shared/feedback.ts`:** `KINDS`, `STATES`, `LIMITS`; `detailsOf(from)`, which picks the fields of the spec's section 2 out of `{ versions, browser, stage, trouble, view, look, lines }`; `readDetails(unknown)`, the same picking over details that arrived;
  both use one list of fields with a check for each, so they cannot differ. `readWords(text)` trims, counts code points and refuses control characters.
- It imports nothing of Node or of the page, so both sides can use it.
- **Jobs:** `JOBS` is copied from `leafpeek/builtin/status_bar.py`. A plain test reads that file's tuple and compares, so a new job cannot be forgotten. **`STAGES` and `TROUBLES`** stand there too, and a plain test compares them with the types in `sharing.ts`. In step 4 that file takes its types from them, so that the compiler refuses one that is not on the list.
- **New `test/plain/feedback.test.ts`:** criteria 3 (made-up part), 4 and 5 (the function), and that `readDetails(detailsOf(x))` is `detailsOf(x)`. The largest details that the list allows stay below 8,000 bytes.

**Step 2: the table and what is asked of it**

- **New `database/migrations/0004-feedback.sql`,** or the next free number at that time; `NUMBER` in `shared/database.ts`. A `do` block looks in `pg_class` for `public.players` and `auth.users`, and makes `players` with or without the reference, or lets Postgres refuse it. One that is there already is looked at in `pg_constraint` (`confrelid`, `confdeltype = 'c'`) and with `has_table_privilege`; the block raises an error of its own when something is missing. The constraint gets a fixed name, `players_id_fkey`, in the migration and in the operator's text. `database/migrate.ts` turns that refusal (42501), and the block's own, into the sentence.
- **`scripts/site/user.ts`:** `makePlayers`, the text for the SQL Editor; `makeUser` ends with it, for a new site. **`npm run site -- players`** prints it for a site that is there already. `prepare` prints all by itself. Run again, the text changes nothing.
- *(after the review)* Where the user is there already, the first text changes nothing, so `prepare` names `npm run site -- players` for that case. For a `players` with another key or pointer the migration says to drop it first. A database without `auth.users` gets the table without its pointer, and the migration writes that into the log.
- **New `shared/feedback-store.ts`,** apart from step 1's file since the page must not take in `pg`: `saveFeedback`, `feedbackOf(account)`, `listFeedback`, `oneFeedback(id)`, `setState`. `saveFeedback` goes in the order of the spec's section 4, on one client: `begin isolation level read committed`, the three limits with `set local` (`lock_timeout` 1 s, `statement_timeout` 2 s, `idle_in_transaction_session_timeout` 2 s), the questions before the lock, the lock,
  the three questions anew, `players` with `on conflict do nothing`, the insert; each a statement of its own. After a failure it calls `release(error)`. Postgres's 23503 with the constraint `players_id_fkey` means that the account is gone; every other error is thrown on. A connection that Postgres ended while it was idle must not end the program: the pool's and the client's `error` are heard.
- **New `test/database/feedback-store.test.ts`:** criteria 6, 7 and the lock's part of 10. The times are set in the rows, not waited for. **Between two of its questions** the test steps in through a client of its own that `saveFeedback` is given: for the fifth row that is saved between look and count, and for a holder of the lock that stalls.
- **Changed `test/database/supabase-postgres.test.ts`:** criteria 11 and 12, with each of the four wrong `players`, and with a deletion as `supabase_auth_admin`. `whatIsOpen` covers the new tables by itself.

**Step 3: the two addresses**

- **`app/form.ts`:** `readForm(request, longest = 1000)`. The other forms keep their 1,000 bytes. `test/plain/form.test.ts` gets the larger limit, also without a stated length.
- **New `app/feedback/route.ts` and `app/feedback/mine/route.ts`,** both through one function in `app/feedback/answer.ts`: origin, form, sign-in, account, in this order, as `app/sign-out/answer.ts` does.
- 60,000 bytes hold the worst case: 2,000 letters of 12 bytes each in a form, and 8,000 bytes of details at three times their size. It is below the 100,000 of `app/only-ours.ts`, which stays.
- **New `test/database/feedback.test.ts`** with the built app: criteria 5, 8, 9 (the list), 10 (the answers) and 14. For 14, `test/keep-postgres.ts` gets a kind without its two settings for the log.
- **`test/database/attack.test.ts`:** both routes in `ROUTES`, or "the list of routes here is whole" fails. This shows only in the full run, so the project `database` runs whole after this step.
- **`app/only-ours.ts:26`, `docs/design.md:33-34`:** both say that the largest form has 1,000 bytes.

**Step 4: the page and the profile**

- **`app/(player)/pages.ts`:** `#/feedback`. **New `Feedback.tsx`** (the page), **`feedback-words.ts`** (its sentences, and the states' names) and **`send-feedback.ts`** (the two requests, with a limit of 30 seconds, without React).
- **`sharing-words.ts`** and the copy of its sentence in `test/browser/share.test.ts:23`.
- **`sharing.ts`:** `forFeedback()` gives stage, trouble, view, look and lines of the last reader. It takes the view from the reader itself, since the pages get none before Start. `Reader.current()` there names only the look's problem, and gets its numbers too.
- **`Shell.tsx`:** the link at the foot; it holds the words, the kind and the id, so that they outlive a change of the page. The id is made anew as soon as kind, words or details differ from the last try.
- **`Profile.tsx`:** the card "What you sent", which asks only when its button is pressed. **`app/site.css`:** the form's few rules, with the look's names alone.
- **`test/plain/pages.test.ts`,** and new tests of `send-feedback.ts` and `forFeedback()`.
- **New `test/browser/feedback.test.ts`:** criteria 1, 2, 3 (real reader) and 10. It is a file of its own, so that it runs beside `share.test.ts`. The helpers it shares with that file move to `test/browser/pages.ts`.
- **`share.test.ts` and `without-server.test.ts`** open the profile and expect that nothing is asked. They stay so, since the list waits for its button. The project `browser` runs whole after this step.

`Profile.tsx`, `Shell.tsx` and `sharing.ts` are changed on `keep-in-browser` too. This step begins when that branch is in `main`, or on top of it.

**Step 5: the command**

- **`scripts/site.ts`** and new **`scripts/site/feedback.ts`:** the four forms of the spec's section 5. The address of the database comes from `readFile()` in `scripts/site/tools.ts`, and the connection from `optionsFor`.
- It takes the database's address and the place to write to as arguments, as `deploy` takes its helpers, so a test can use a database of its own.
- It asks `checkNumber` first. The pattern of the address moves out of `deploy.ts:15`, so both use it.
- **New `test/database/feedback-command.test.ts`:** criterion 13.
- **By hand, by the operator only:** the first run against the real database.

**Step 6: documents, records, full run.** See below. Then `npm run test:full`, `tcw validate`, and an independent review with most care for step 1, the limits, and what a stranger can send.

## Documentation Sync

| Document | Change |
|---|---|
| `docs/design.md` of the app | New section "Feedback": the list of fields and why nothing is searched for names, the limits, the id made by the page, no checks on a player's text. "The database": `players`, to which each table of players points, in place of the line that ours may point to `auth.users.id` (282). "The pages": the second page of our own. Lines 24 and 33-34 |
| `docs/official-site.md` | Before the version with this goes online, two things: the text of `npm run site -- players` in the SQL Editor, and the firewall's rule changed so that `/feedback` may have up to 99,999 bytes (the limits' spec, "For other items"). The command for feedback, that its output is a stranger's text, and that none of it is committed |
| The privacy notice (`app/privacy/Notice.tsx`) [User-Visible] | What feedback holds, who reads it, how long it stays |
| `README.md` of the app | Line 15, what the site gets; what the page sends; the `psql` line for whoever hosts a copy |
| `docs/release-notes/upcoming/<this item's folder>.md` [User-Visible] | For players of the site |
| `docs/capabilities/`, `docs/taxonomy/` | As `capabilities.yaml` declares |
| `docs/design.md`, 14.5 [Design-Decision] | One line: what leaves a player's computer with feedback, and that names cannot |

**Not fired:** the repository's `README.md` (nothing of the site stands there that this changes), `docs/displays.md` and `docs/plugins.md` (no message and no interface changes), `docs/compatibility.md` (no reader changes), `AGENTS.md` and `CONTRIBUTING.md` (no new guard or command for contributors).

## Dependencies

- **`keep-in-browser`** (`2026-12-22-plugins-data-saved-in-the-browser-one`): step 4 changes the same files. A blocker of this item. Steps 1 to 3 and 5 need nothing of it.
- **The privacy notice** (`2026-12-20-server-part-10-for-operators-docs`), its first part: a blocker, since this is the first thing that the site keeps of a player's own words.
- **Deleting an account** (`2026-12-20-server-part-8-kept-between-visits`) needs nothing of this item. Its spec leaves open whether our user may point to `auth.users`; the spec's section 3 answers it.
- **The limits' item** may change the numbers. Its firewall rule for bodies must let `/feedback` through, if it is on by then.

## Verification: what tests cannot check

- **Whether the details are enough to find a real fault:** the owner sends one of their own while playing, and we try to find the cause with it alone.
- **The real database:** the operator runs the text of `npm run site -- players` in the SQL Editor before the version goes up, and `npm run site -- feedback` once it is live.
- **The real firewall:** its rule is changed before the version goes up. Then the operator sends one problem of 2,000 letters outside the Latin alphabet, which is more than 10,000 bytes as a form, and it is saved.
- **Whether players understand the page:** the QA plan.
