# Implement round 1

Branch `late-answer`, on `main` at `b70bc367`. All four steps of the plan.

## What was done

1. **The names,** `shared/names-of-cookies.ts`, with a test that writes them out in full.
2. **`open` in `shared/sign-in.ts` translates.** The end of a sign-in sets `-now1` first, then its cookies, then clears whatever was there.
3. **Answers that are held back,** in `test/browser/accounts.test.ts`: a renewal with `/news` and with a page, both sign-outs, the deletion, Bob signing out before the answer comes, and Bob at Discord.
4. **The privacy notice, the documents, the capability and the release notes.**

## Seen while building

- **Each held-back test was tried with the code before,** with `shared/sign-in.ts` of `main`: the five answers and "and out again" fail there, and pass now. The one with Bob at Discord passes with both.
- **The test of the deletion proved nothing at first:** its server had no key, so nothing was deleted and the answer was 503. The test now asks for 204.
- **Two pages at the same address wait for each other in Chromium** while the first answer is held back. So Ann's page is opened at `/?ann`.
- **`-now` is left alone when it is no such text,** and is not cleared: that answer could be late too.
- **The old test about a late renewal** passed only because Ann's page gave its question up. The new ones take its place.

## After the two reviews

- **Two test files still expected no cookie after signing out:** `sign-out.test.ts` and `supabase-away.test.ts`. The whole `database` project showed it, which had not run before the push.
- **Only the library's three names count as an attempt's.** Before, any name that ended in `code-verifier` did, and one with an odd character broke a good sign-in off.
- **That a sign-out leaves attempts alone has a test now,** in `test/database/sign-in.test.ts`. The held-back test with Bob at Discord could not show it, since Ann's request carried no attempt.
- **The privacy notice says how long each cookie stays,** those of a cancelled sign-in too.
