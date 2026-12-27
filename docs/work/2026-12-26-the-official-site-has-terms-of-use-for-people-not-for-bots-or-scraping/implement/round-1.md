# Implement, round 1

Branch `site-terms`, worktree `.claude/worktrees/site-terms`. Not merged, and not online.

## What was done

1. **The page.** `/terms`, with the official text and the one for a copy (`app/terms/`). The contact's links moved out of the privacy notice into `app/Contact.tsx`, which both pages use.
2. **`/robots.txt`** is a route (`app/robots.txt/route.ts`), with the headers and the policy of every other address.
3. **The links:** one line before the sign-in button, the foot of `Gate`, the profile, the privacy notice.
4. **Bringing a version online** asks for `/terms` and `/robots.txt`, and stops when one is wrong.
5. **Documents:** the app's README, `design.md`, `official-site.md` and `.env.example`; `docs/for-developers.md`; a release note.

## Tests

- `npm test`: 944 passed, and the type check.
- `npm run test:full`: 105, 485 and 132 passed, none failed. After it only documents and a comment in `.env.example` changed.
- `tests/test_official_web_app_apart.py` is among 9 Python tests that passed. The whole Python suite was not run: no Python file changed.
- `npm run test:container` was not run: no file of the container changed.
- The new tests of `proxy.ts` and of bringing a version online failed before the code was there. Those in `privacy.test.ts` and `pages.test.ts` need a build, and ran only after the code was written, so they were never seen to fail.
- `/terms` and the sign-in page were looked at 390 and 1280 pixels wide, with a made-up contact. Nothing scrolls sideways.

## What the plan or spec got wrong

- **The pictures did not come from `npm run dev`,** which always sets a local address and so shows a copy's text. They came from the built app with the official address among made-up settings.
- **`npm test` failed at the start,** for a reason of its own: `leafpeek/held.py` is on main, and the list of LeafPeek's parts in `shared/feedback.ts` lacked it. Mended in a commit of its own (8795e124).
- **The wording was narrowed in one place.** The limit on how often an address may ask holds for the reader's files alone, so the page says "for some of what this site gives out".

## Records

New: the capability `official-web-app/terms-of-use`. No rejection is answered; this is the first round.
