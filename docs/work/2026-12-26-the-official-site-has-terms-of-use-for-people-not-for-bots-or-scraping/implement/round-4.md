# Implement, round 4

Branch `site-texts`, from `site-terms` (3482da02). Not merged, and not online. A reviewer read both texts against the code. Every sentence must be true for the version that goes online with the agreement of new accounts switched off.

## What was done

1. **The Privacy Policy says nothing of agreeing to the terms,** since nobody is asked. What its number 1 must add stands in `docs/official-site.md` of the web app, "Asking players to agree".
2. **It says what outlives a deletion:** a saved copy of a picture, the AI assistant's record on the operator's computer, the note of a broken-off sign-in, the logs, what Anthropic has received, and a backup that Supabase makes when it pauses the project.
3. **It says more exactly** what comes from Discord, what the assistant gets, how long Anthropic says that it keeps it, and what Vercel's terms allow on the free plan.
4. **Plainer sentences** in the terms and on the sign-in page. The text for AI agents names the same four addresses as the terms.
5. **The page that asks to agree** (still off): the browser itself points at a missing tick, so the other one stays. The line for people under 16 stands above both boxes.
6. **Tests:** one fails when the Privacy Policy, the terms or the sign-in page speak of agreeing while `SINCE` is not set. `titles.test.ts` finds "privacy page" as a third title.

`docs/privacy.md`, the capabilities `privacy-notice` and `agreement`, and two release notes say the same.

## Not known

Whether Anthropic and Vercel may train AI models with what they get: nobody has looked at these settings. The text names both cases.

## Tests

- `npm test`: 973 passed, and the type check.
- With the database (`privacy`, `agreement`, `kept`): 74 passed. In the browser (`official`, `agreement`, `pages`, `delete`): 61 passed.
- `tcw validate`: 0 errors.
- Not run: the rest of `npm run test:full`, and `npm run test:container`.
