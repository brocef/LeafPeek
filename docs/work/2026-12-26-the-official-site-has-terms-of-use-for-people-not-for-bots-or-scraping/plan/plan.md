# Plan: the official site has terms of use

All paths are in `official-web-app/` unless another folder is named. Tests come first in each step.

1. **The page.** `app/Contact.tsx` (taken out of `app/privacy/Notice.tsx`, which then uses it), `app/terms/page.tsx`, `app/terms/Terms.tsx`, and `/terms` in `NOT_RENEWED` in `proxy.ts`.
   Proof: `test/database/privacy.test.ts` (both texts, the same for everybody, open while Supabase is away), `test/plain/policy.test.ts`, the list of routes in `test/database/attack.test.ts`. Criteria 1, 2, 3.
2. **`/robots.txt`.** `app/robots.txt/route.ts`, and the address in `NOT_RENEWED`. Proof: the same three test files. Criteria 3, 4.
3. **The links.** `app/Gate.tsx`, `app/sign-in/page.tsx`, `app/(player)/Profile.tsx`, `app/privacy/page.tsx`. Proof: `test/browser/pages.test.ts`, and the sign-in line of the official site in `test/database/privacy.test.ts`. Criterion 5.
4. **Bringing a version online.** `scripts/site/ask.ts` asks for both addresses; `test/site/programs.mjs` answers them. Proof: `test/two-builds/deploy.test.ts`. Criterion 6.
5. **The capability** `official-web-app/terms-of-use`.
6. **The whole run:** `npm test`, `npm run test:full`. Criterion 7.

## Documentation Sync

- `README.md` of the app: that the official site is for people, and what a copy's `/terms` says.
- `docs/design.md` of the app: a section on the terms and `/robots.txt`.
- `docs/official-site.md` of the app: the day in the text, blocking an address, closing an account.
- `docs/for-developers.md` in the repository ([Building-On-LeafPeek]): the official site offers no interface.
- `docs/release-notes/upcoming/<this item's folder>.md` ([User-Visible]).
- `docs/privacy.md` ([Privacy]) does not fire: nothing that is read, kept or sent changes.

## Verification

Look at `/terms` and the sign-in page at a phone's and a desktop's width, from the local development server with a made-up contact.
