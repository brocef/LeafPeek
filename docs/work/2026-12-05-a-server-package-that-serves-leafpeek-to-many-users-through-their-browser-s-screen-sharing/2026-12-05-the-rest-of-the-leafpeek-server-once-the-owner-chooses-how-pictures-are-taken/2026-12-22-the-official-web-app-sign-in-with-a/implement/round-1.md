# Round 1: signing in with a typed name, for local development only

Branch `name-sign-in`, worktree `.claude/worktrees/name-sign-in`. Paths are inside `official-web-app/`.

## What was done

1. **The settings.** `LEAFPEEK_NAME_SIGN_IN=yes`, its conditions, and Discord's settings optional with it (`shared/settings.ts`). `shared/development.ts` lets a program ask
   the run of `npm run dev` whether it is there. Every program calls `startSettings` at its start.
2. **Names and accounts.** `shared/names.ts`, and in `shared/sign-in.ts` a plugin of our own for Better Auth, with one function that has no address. No migration.
3. **The route and the page.** `app/sign-in/name/route.dev.ts`, `app/sign-in/ByName.tsx`, and the guard in `app/only-ours.ts`.
4. **Off.** The route is in no build; tests look at the build, the pages and the answers.
5. **Docker.** Compose stops when `.env` holds the setting.
6. **Records and documents:** the capability `official-web-app/sign-in`, the term `account`, the README, `.env.example`, `docs/design.md`, `docs/development.md`.

## Tests

- `npm test`: 125 passed, and the type check.
- `npm run test:full`: database 321 passed, browser 11 passed.
- `test_official_web_app_apart`: 5 passed. `check-rules`: nothing found. `tcw validate`: 0 errors.
- `npm run test:container`, once: **38 passed, 2 failed.** Both were new, and the fault was in the tests: they looked for no container at all, after tests that had made some.
  They now come first. Only their group was run again: 3 passed. The whole was not run a second time.

## Each safety rule broken once

A test failed for every one of these:

- any value of the setting counts as on; production mode, the address, the database or the missing run not looked at; the run not asked, in each program;
- `next build` not writing "production" into the check; the route in the build; the form on every page;
- the session program listening for others; Next.js listening for others; its guard on connections gone;
- `Origin`, `Host`, content type or length not checked; the development tools' WebSocket not checked;
- sessions of name accounts counting with the setting off; a name's made-up address written like a Discord id's;
- a name in a program's output; an error in Postgres's log; capitals made small before the letters are looked at.

Two rules had no test at first: the session program listening for others, and the guard on connections. Both have one now. Compose's stop was seen missing by hand: before the change,
`docker compose config` went through with the setting.

## What the spec and plan got wrong

- The plan had no test for the guard on connections: `test/plain/only-this-computer.test.ts` was added.
- `next dev` allows one run in a folder at a time, so all tests that need it are in one file. `docs/development.md` says so.

## Not done

- **The QA plan is no comment of the item.** It stands at the end of the spec, for whoever moves the item: the agents of this run post no comments.
- Not tried on Windows, nor in the owner's Chrome.
