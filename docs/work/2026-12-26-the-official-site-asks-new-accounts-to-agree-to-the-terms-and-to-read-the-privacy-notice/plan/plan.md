# Plan: new accounts agree to the terms and read the privacy policy

Paths are in `official-web-app/` unless another folder is named. In each step the tests come first, and are seen to fail. Until step 8 nothing switches the agreement on but a test.

1. **The titles and the marks.** "Terms of Service" and "Privacy Policy" in `app/`, `shared/problems.ts` and `app/programs.ts`; `data-version` on each official text (`app/Agreement.tsx`) and `data-contact` on the link in `app/Contact.tsx`.
   Proof: a new `test/plain/titles.test.ts` looks through every source file; `test/database/privacy.test.ts`, `test/browser/pages.test.ts`. Criterion 14, second half.
2. **The numbers.** `shared/agreement.ts` (the entries and which one counts), `app/terms/versions.ts` and `app/privacy/versions.ts` (the text of each number; 0 is today's `official.tsx`), `test/checksum.ts` (how a checksum is worked out).
   A text gets whom to write to and the button of `DataHere.tsx` from outside, so that fixed words can take their place. Proof: `test/plain/agreement.test.ts`. Criterion 11.
3. **The setting** `LEAFPEEK_AGREEMENT_SINCE`: `shared/settings.ts`, `.env.example`. Proof: `test/settings.ts` (`BROKEN`), `test/plain/settings.test.ts`, `test/database/next-start.test.ts`. Criterion 9, last sentence.
4. **The table.** `database/migrations/0007-agreements.sql`, `NUMBER` in `shared/database.ts`, `shared/agreement-store.ts` (looks up and stores).
   Proof: `test/database/agreement-store.test.ts`, `migrate.test.ts`, `kept.test.ts`, `supabase-postgres.test.ts`. Criteria 2, 12, 13.
5. **Deleting under a condition,** the riskiest change, alone: `deleteAccount` in `shared/sign-in.ts` takes a question that it asks between identifying and deleting, and says whether the deletion itself was asked for. `app/delete-account/route.ts` gives none.
   `Player` gets the time at which the account was made. Proof: `test/database/delete-account.test.ts` passes unchanged.
6. **The two addresses.** `app/agreement/answers.ts` holds both functions, which take the entries; `app/agreement/route.ts` and `app/agreement/decline/route.ts` call them. New sentences in `shared/problems.ts`.
   Proof: `test/database/agreement.test.ts`, one test for each cell of the table; `attack.test.ts` (list of routes). Criteria 2 to 6, 9.
7. **The page, and what is refused.** `app/AgreementPage.tsx`, `app/(player)/page.tsx`, `app/player.ts` (the reason goes along), `app/sign-in/page.tsx`, `app/feedback/answer.ts` with its two callers, `app/OverlayWaits.tsx`, `app/site.css`.
   Proof: `test/database/agreement.test.ts`, `test/browser/agreement.test.ts`. Criteria 1, 7, 8, 14, 15.
8. **Bringing it online.** `scripts/site/agreement.ts`, `scripts/site/ask.ts`, `scripts/site/deploy.ts`, `test/site/programs.mjs`. Proof: `test/two-builds/deploy.test.ts`. Criterion 10.
9. **Today's privacy text** (`app/privacy/official.tsx`): the new row, an account without an answer, the day. Proof: `test/database/privacy.test.ts`.
10. **The records:** the new capability `official-web-app/agreement` and the six changed ones.
11. **The whole run:** `npm test`, `npm run test:full`, `tcw validate`, `python -m leafpeek check-rules leafpeek/`.

## Documentation Sync

- `official-web-app/docs/design.md`: a section on the agreement; the two texts and their numbers; deleting; the table.
- `official-web-app/docs/official-site.md`: switching it on, the rules about `SINCE`, going back, the query for a record, the command's new messages.
- `official-web-app/README.md`: the new titles.
- `docs/privacy.md` ([Privacy]): what the site keeps once it asks.
- `docs/release-notes/upcoming/<this item's folder>.md` ([User-Visible]): the titles. The agreement itself is off, and is named as coming.
- The other entries do not fire: nothing outside the web app changes.

## Verification

- Pictures of the agreement page and of the sign-in page with the agreement on, at 390 and 1280 pixels, with a made-up account.
- The lawyer's drafts of both texts are put in as number 1 for a look and for the checksum, and taken out again. Nothing of them is committed.
- Not checked: the real site, Supabase's own SQL Editor (its Postgres and its user stand in), and Vercel's handling of the new setting.
