# Implement, round 1

Branch `site-terms`, worktree `.claude/worktrees/site-terms`. Not merged, and not online. The agreement is off: `SINCE` in `scripts/site/agreement.ts` holds nothing, and both texts have number 0.

## What was done

1. **Titles and marks:** "Terms of Service" and "Privacy Policy" everywhere. Each official text carries its number, and the link to whom to write to a mark.
2. **Numbers and checksums:** `shared/agreement.ts`, `app/terms/versions.ts`, `app/privacy/versions.ts`, `test/checksum.ts`.
3. **The setting** `LEAFPEEK_AGREEMENT_SINCE`. A wrong time stops the app at its start.
4. **The table** `agreements` (`0007-agreements.sql`) and `shared/agreement-store.ts`.
5. **`deleteAccount`** takes a question that it asks between identifying and deleting. `/delete-account` gives none and works as before.
6. **The two addresses** `/agreement` and `/agreement/decline` (`app/agreement/answers.ts`).
7. **The page, the sign-in page, and the refusal** of `/feedback` and `/feedback/picture`.
8. **The deploy command** hands the time over, compares it with the site, and looks for marks in the texts.
9. **Today's privacy text** says what is kept "once we ask you to agree".

## Tests

Run on commit 45f802d1; only records changed afterwards.

- `npm test`: 973 passed, and the type check.
- `npm run test:full`: 127 passed for the builds, 547 with the database, 148 in the browser.
- An earlier full run had 1 failure: `test/browser/delete.test.ts` still looked for the old words of a link in the profile. The test was corrected.
- **Broken on purpose:** most tests were written with or after the code, not before it as the plan asked. So nine rules were taken out one at a time (agreed accounts kept, the tick, accounts not asked, the unknown deletion and its way to the sign-in page, the numbers, both refusals, copies).
  Each time at least one test failed. The deploy command's checks, the page's behaviour in the browser and the checksums were not broken this way.
- `tcw validate`: 0 errors. `check-rules leafpeek/`: no forbidden names.
- **The drafts for the lawyer** were put in as number 1 for a look and for the checksum, at 390 and 1280 pixels. Nothing scrolls sideways, and both checksums could be worked out. They were taken out again, and nothing of them is committed.
- Not checked: the real site, Supabase's own SQL Editor, Vercel's handling of the setting, a browser other than Chromium, and `npm run test:container`.

## What the plan or spec got wrong

- **An account that is not to be asked never waits for our database,** also when it presses a button on an old page. The spec's table put "Our database does not answer" first. `docs/design.md` has the order as built.
- **The query for a record needs no right given first.** On Supabase's Postgres the Editor's user may read every table. The line that gives the right stands in the document in case that changes.
- **The spec's "Each has an automatic test"** holds for the page and both addresses with the texts of number 0, since there is no other yet. Numbers of a test's own are tried through the functions behind the addresses.
- **The plan's `agreement-store.test.ts`** does not exist: its cases are in `agreement.test.ts` and `supabase-postgres.test.ts`.

## Records

- New capability `official-web-app/agreement`, with the status Partial, since it is off. Changed: `sign-in`, `privacy-notice`, `terms-of-use`, `delete-my-data`, `feedback`, `profile`.
- `official-web-app/docs/design.md`, `official-web-app/docs/official-site.md`, `official-web-app/README.md`, `docs/privacy.md`, and a release note.

It answers no rejection. The spec took in what its fourth review asked for.
