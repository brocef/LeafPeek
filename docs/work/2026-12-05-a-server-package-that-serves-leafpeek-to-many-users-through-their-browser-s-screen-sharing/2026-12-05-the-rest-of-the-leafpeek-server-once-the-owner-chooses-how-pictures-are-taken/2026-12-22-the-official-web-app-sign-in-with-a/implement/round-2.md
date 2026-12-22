# Round 2: the settings files

It answers no rejection: the owner decided on the settings files on 2026-12-22, while round 1 was being built. Branch `name-sign-in`, on top of round 1, with `origin/main` merged.
Paths are inside `official-web-app/`.

## What was done

- **The files:** `.env.development` and `.env.production`, tracked and without secrets. `.env.example` is gone; the explanations stand in the patterns, `settings/env.<environment>.local`.
- **`npm run settings`** (`scripts/settings.ts`) makes the two local files where they are missing. `npm run library` runs it, and `npm run dev` makes the one of development.
- **`npm run dev`** takes the environment, then the local file, then the tracked one, and skips empty values. It stops at a leftover `.env` or `.env.local`.
- **Docker:** `compose.yaml` only takes in `compose.app.yaml` with both settings files, so the README's commands are as they were.
- **The container tests** run in a copy of the repository, with settings files of their own. Before, they gave Compose a file by an option, which would have hidden a mistake here.
- The README, `docs/`, the sentences that name a file, and the spec of part 2.

## Tests

- `npm test`: 141 passed, and the type check. `npm run test:full`: database 321 passed, browser 11 passed.
- `npm run test:container`, whole: 44 passed. So the two that failed in round 1 are also seen passing in a whole run. After it, only `scripts/`, a plain test and `docs/` changed.
- `test_official_web_app_apart`: 5 passed. `check-rules`: nothing found. `tcw validate`: 0 errors.

**Broken once, each noticed by a test:** an empty value hiding another; the tracked file winning; a file being replaced; its mode; the old file accepted; a secret in a tracked
file; the order of the files in Compose; the local file left out there; an empty secret there; the stop at the setting for names.

## What the plan got wrong

- **Next.js replaces `$NAME` inside a value,** also in one that the environment already has. The session program would not, so the two could have had different values. `npm run dev` now refuses a `$`.

## Known, and not closed

- **Docker says nothing of a leftover plain `.env`.** Compose reads that file by itself and lets it win over both others. `npm run settings`, `npm run library` and `npm run dev` do say so.
- **Dependabot** should find the Postgres image in `compose.app.yaml` by the file's name. That was not tried.
- `cp -n` in the README was tried on a Mac only.
