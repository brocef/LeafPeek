# Round 1: the pages change without the server, and show the account they are connected as

Steps 1 to 3 of the plan, the first of its two merges. **Steps 4 to 6, the reader's files, are not begun.** Branch and worktree `web-app-reader-files`. Paths are in `official-web-app/`
unless they begin with `web/` or `docs/`.

## What was done

1. **The library:** `App` takes `notices` (`web/library/src/pages/App.tsx`). The local app was built again.
2. **One page:** `app/(player)/page.tsx`, `Shell.tsx`, `pages.ts`, `Profile.tsx`. The pages stand behind `#`; the old addresses are unknown pages.
3. **The account:** `shared/mark.ts`. The renewal's answer, the welcome and both sign-out forms hold the mark. An open page renews every 24 hours.
4. **The version:** `shared/version.ts`, worked out by `container/start.ts`, told by the welcome (`shared/messages.ts`).
5. **Records and documents:** the capabilities `plugin-pages` and `profile`, `docs/design.md`, `docs/development.md`, `README.md`, `.env.example`, LeafPeek's `docs/displays.md`, a release note.

## Tests

- In `official-web-app/`: `npm test` 216 passed; `npm run test:full` 1, 346 and 33 passed (build, database, browser). The browser tests passed three times more in a row.
- `npm run test:container`, since `container/start.ts` changed: 48 passed.
- At the root: `npm test` 590 and 6 passed; `npm run check:next` passed; `check-rules` found nothing; `tcw validate` 0 errors.
- Python: `test_built_app`, `test_official_web_app_apart`, `test_no_fixed_sleeps` and `test_web_library`, 67 passed. The full Python tests were not run.

**Seen failing before the change**

- Step 1: 21 tests. Step 2: 11 browser tests, the import rule, and `pages.test.ts` for lack of its file.
- Step 3: 19 plain tests, the new ones about marks, the welcome and the start, and 5 browser tests. `messages.test.ts` and `version.test.ts` failed only for lack of their files.
- Criterion 4(c) held before, so its test passed at once. With the code 4401 not looked at, it failed.

**With real builds,** by hand: another text of the 404 card kept the version, and another word on a player's page changed it.

## What the plan and spec got wrong

- **The words for how one signs in come from the server.** In the script they would break the rule that no file for the browser mentions signing in with a name alone.
- **"Try again" needed a little script** (`app/Again.tsx`), while the database is away: a plain link loses what stands behind `#`, and led to the Overview.
- **`versionOf` does not take the reader's folder yet.** There is nothing to read before step 4.
- **Postgres is not stopped itself** in `test/browser/without-server.test.ts`: the stand-in before it, `test/silent.ts`, cuts every connection and refuses new ones.

The plan was corrected for these.

**Not in the plan:** both sign-out routes now refuse a body that is no short form (415, 413), by the code that signing in by name used (`app/form.ts`).

## Good to know

- After signing out, Back leads to `/sign-in#/profile`: a browser keeps what stands behind `#` when it is sent on. It has no effect.

## Not done

- Not tried on Windows, which the plan asks for before the merge, nor in a browser with a window.
