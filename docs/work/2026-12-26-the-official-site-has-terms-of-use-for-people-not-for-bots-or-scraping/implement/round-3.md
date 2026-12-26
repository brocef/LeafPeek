# Implement, round 3

Branch `site-terms`, worktree `.claude/worktrees/site-terms`. Not merged, and not online. This round answers the four findings of the review of 43921eb1, which called the change ready (comment of 2026-12-26, 21:52 UTC).

## What was done

1. **The deploy command looks for marks, not words,** in `/terms` and `/privacy`: the text's number, and the link to whom to write to. Each `official.tsx` names the tests that read its words.
2. **Bot Protection only writes down what it sees** and stops nobody. `docs/design.md` said that it holds programs off. `docs/official-site.md` says that "Challenge" could shut AI agents out of the four addresses that they may read.
3. **A copy answers 404 for `/robots.txt`,** as before this item. Its rules are its runner's.
4. **Tests that can fail:** `test/browser/official.test.ts` looks at the text for programs (seen, with its links, below the interface), and at a table in a narrow window with its roles. `test/two-builds/deploy.test.ts` has a case for a wrong `/llms.txt`.

The pages are now called "Terms of Service" and "Privacy Policy", which the item about agreeing to them brought along.

## Tests

Run on commit 45f802d1; only records changed afterwards.

- `npm test`: 973 passed, and the type check. `npm run test:full`: 127, 547 and 148 passed.
- **Broken on purpose, one at a time:** the notice hidden in seven ways, its links gone, the rule of `.lp-app` gone, the table's rules for a phone, its column names and its roles gone, and the comparison of `/llms.txt` gone. A test failed each time. The roles were first missed, and the test was made stricter.
- Not run: `npm run test:container`.

## What the plan or spec got wrong

- **Round 2 gave copies a `robots.txt` that shuts everybody out.** That set a rule for whoever runs one.
- **Three tests still read words of the official texts:** `privacy.test.ts`, `official.test.ts` and `schedule.test.ts` (the 28 days, which must be true for the code). They are meant to fail when such a sentence goes, and the texts name them.

## Records

Changed: the capability `official-web-app/terms-of-use`, `docs/design.md` and `docs/official-site.md` of the web app, and the release note. There is a new QA plan.
