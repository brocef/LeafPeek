# The reviews of the first stop

23 December 2026. The orchestrating session wrote this round. It covers steps 1 to 6 of the plan, which the owner's own trial needs. Steps 7 to 13 are the second stop, before players come.

## Who reviewed

| What | By | Result |
|---|---|---|
| 3ef8089a, reaching the database | Codex (read-only), and the orchestrating session | One mend taken (0ef50517) |
| 635fce06, the reader's files | Codex, and the orchestrating session | Nothing that stops the trial |
| 71197231, the command | Codex, and the orchestrating session | Three mends taken (2a493f0a) |
| 969fea6d, all parts joined | Codex | No defect found |

**Taken**
- No setting of the environment switches off the check of the pooler's certificate.
- `prepare` stops when Vercel has no key of Supabase's and none is given, and no longer asks for the pooler's address.
- After a failure the command no longer speaks of a version before when there is none.
- Strangers are asked for before the database is touched.

**Left for the second stop**
- When the database is away at the start, its number is not looked at again later.
- `closed.ts` looks at tables and views, and not at functions.
- An address in the form of a reader's file that does not exist gets a 404 without our policy.
- An older commit of `main` can be sent without a warning.
- Another password for the database cuts off the version that is still serving.
- A migration can break the version before.

## Seen at the real Vercel and Supabase before the first deployment

- `vercel` 69.10.0 knows every option that the command uses, and its answers have the expected form.
- The project's Root Directory was `official-web-app`. It must be empty, and is now.
- The user `leafpeek_app` can sign in, has no special right, and does not reach the players' sign-ins.

## Runs of the tests

| Where | What | Result |
|---|---|---|
| Mac, 969fea6d, the joined branch | `npm test` at the root | 712 passed |
| Mac, 969fea6d | All Python tests | 12,496 passed, 157 skipped; 141 timing tests passed |
| Mac, 969fea6d | The web app: plain, build, database, browser | 468, 94, 257 and 60 passed |
| Mac, 969fea6d | The web app's containers | 59 passed, 1 failed: Docker's cache gave the image the made-up reader of an earlier test, as on `main`. Mended by 22e8bc8c: all 39 tests of that file and the 19 of the two others pass |
| Windows, c01fa250 | The web app: plain, build, database, browser | 460, 50, 254 and 59 passed; the command's tests are skipped there |
| Windows, c01fa250 | All Python tests | 12,157 passed, 480 skipped; 139 timing tests passed |
