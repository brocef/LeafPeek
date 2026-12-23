# Round 2: five findings of the code review of round 1

Steps 4 to 6 of the plan, the reader's files, are still not begun. Branch and worktree `web-app-reader-files`. Paths are in `official-web-app/`.

## What was done

1. **A form whose connection is cut off** wrote `Error: aborted` with its stack into the log, on both sign-out routes. `app/form.ts` now answers 400. `attack.test.ts` tries it on every route: no other
   one had the fault. Signing in with a name reads its form by the same function, which `test/plain/form.test.ts` tests by itself.
2. **The rule against loading script later** (`test/plain/imports.test.ts`) follows the imports from `Shell.tsx`, so it covers `app/Problem.tsx`, `app/Again.tsx` and later files. It still covers all of `app/(player)/`.
3. **"Try again"** is also tested from `/?problem=still_signed_in#/settings` (`test/browser/pages.test.ts`).
4. **The account's mark:** `test/plain/mark.test.ts` shows that another secret gives another mark, and the same one the same.
5. **"Sign out everywhere" without a session** ended nothing and looked as if it had worked. The sign-in page now says: "You were already signed out in this browser. Your other devices may still be signed in: sign in
   again to sign out everywhere."

`docs/design.md` was changed for 2 and 5. No capability record was changed.

## Tests

- `npm test`: 219 passed. `npm run test:full`: 1, 354 and 35 passed (build, database, browser).
- `check-rules` found nothing; `tcw validate`: 0 errors.
- Not run: `npm run test:container`, the root's `npm test`, the Python tests.

**Seen failing:** the tests of 1 and 5 before the change. The code of 2, 3 and 4 was right already, so it was broken for a moment: `import()` in `Again.tsx`, `next/link` in `Problem.tsx`, "Try again" without its
`replaceState`, a mark without the secret. Each time the new test failed.

## Good to know

- **The sentence says "may still be signed in",** not "are": when the button is pressed twice, the first press has signed the other devices out, and the second finds no session.
- **`test/build/version.test.ts` of round 1 is not in Git:** the root's `.gitignore` ignores every folder named `build/`. In a fresh clone `npm run test:full` has no such test. Not changed here.
