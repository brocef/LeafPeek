# Implement, round 2

Branch `site-terms`, worktree `.claude/worktrees/site-terms`. Not merged, and not online. This round answers the additions to the request, and no rejection.

## What was done

1. **A text for AI agents and other programs** ends every page of the official site (`app/ForPrograms.tsx`, `app/programs.ts`). It is visible, and in the server's HTML.
2. **`/llms.txt`** says the same on the official site, and answers 404 on a copy.
3. **`/robots.txt`** of the official site allows `/terms`, `/privacy`, `/llms.txt` and itself, and nothing else. A copy's allows nothing and names no terms.
4. **`/terms`** says what programs may read. It no longer says that signing in is agreeing, and neither does the sign-in page, which now says for how long one stays signed in.
5. **Each official text is one file** with its day (`app/terms/official.tsx`, `app/privacy/official.tsx`). `app/Agreement.tsx` draws them with a list of the parts on top, and tables that fit a phone. The words of the privacy notice did not change.
6. **`npm run site -- deploy`** compares `/robots.txt` and `/llms.txt` with what the code says.

## Tests

- `npm test`: 945 passed, and the type check.
- `npm run test:full`: 107 passed for the two builds. Of the database tests 488 passed and 2 failed. Both faults were in the new tests: one compared words across a link, the other asked for the sign-in page while signed in, which leads on to `/`. After the correction
  `privacy.test.ts` passed whole (25), and the browser tests, which had not run, passed (132). Only that test file changed in between, so the other database tests were not run again.
- The new tests failed on the build from before the change.
- Not run: `npm run test:container`, since no file of the container changed, and the Python suite, since no Python file changed.
- Looked at, 390 and 1280 pixels wide, as the official site with a made-up player: the terms, the sign-in page and the player's page. The long drafts of both texts were put in for a look, and taken out again.

## What the plan or spec got wrong

- **Round 1 said "By signing in you agree".** That would have contradicted the page on which new accounts will agree.
- **Round 1 shut crawlers out of the terms themselves.** The owner wants programs to be able to read the rules.
- **The table of the privacy notice was too wide for a phone:** with the longer draft its last column was out of sight.

## Records

Changed: the capability `official-web-app/terms-of-use`. The request and the spec have a part "Added", and there is a new QA plan.
