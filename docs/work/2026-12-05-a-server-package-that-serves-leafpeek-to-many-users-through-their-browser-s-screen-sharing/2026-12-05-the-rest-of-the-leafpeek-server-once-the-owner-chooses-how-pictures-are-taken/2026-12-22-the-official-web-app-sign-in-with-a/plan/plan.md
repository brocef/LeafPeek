# Plan: sign in with a typed name, for local development only

Paths are inside `official-web-app/`. Each step begins with its tests, seen failing. Numbers in brackets are the spec's criteria.

1. **The settings.** `shared/settings.ts`: `nameSignIn`, the conditions, Discord optional. `shared/development.ts` (new): the run that answers for itself, and
   `startSettings`, which every program calls at its start. Callers: `database/migrate.ts`, `container/settings.ts`, `container/start.ts`, `session/main.ts`,
   `instrumentation.ts`, `scripts/dev.ts`. Tests: `test/plain/settings.test.ts`, `test/plain/development.test.ts` (new), `test/database/name-off.test.ts` (new). [3, 4, 12]
2. **Names and accounts.** `shared/names.ts` (new): the rule. `shared/sign-in.ts`: the plugin, `signInByName`, and which sessions count.
   Tests: `test/plain/names.test.ts` (new), and with step 3. [2, 9, 10]
3. **The route and the page.** `app/sign-in/name/route.dev.ts` (new), `app/sign-in/page.tsx`, `next.config.mjs`, `app/only-ours.ts`.
   Tests: `test/database/name-sign-in.test.ts` (new; `npm run dev` with plain requests), `test/browser/dev.test.ts`,
   `test/plain/only-this-computer.test.ts` (new), with `test/dev.ts` (new) to start `npm run dev`. [1, 2, 5, 6, 9, 10, 11]
4. **Off.** `test/database/name-off.test.ts`: the build, the pages and the route. [7]
5. **Docker.** `compose.yaml`; `test/container/compose.test.ts`. [8]
6. **Break each safety rule once**, and see a test fail. The list goes into the implement round.

## Documentation Sync

- `README.md` of the app ("Without Docker, for developers"), `.env.example`, `docs/design.md`, `docs/development.md`.
- The records: the capability `official-web-app/sign-in`, the term `account`.
- **Release note:** none. The app is not released, and only a developer of it would notice.
- The other documents of the project do not name this, and stay.

## Verification

Everything is tested by programs but the real Chrome, which the spec's QA plan covers.

## Added 2026-12-22: the settings files

7. **The files and the command.** `.env.development`, `.env.production`, `settings/env.<environment>.local`, `scripts/settings.ts`, `scripts/dev.ts`, `package.json`; `.env.example` becomes a list to read.
   Tests: `test/plain/settings-files.test.ts` and `test/plain/example.test.ts` (both new), `test/browser/dev.test.ts`. [13, 14, 15, 17, 18]
8. **Docker.** `compose.yaml` takes in `compose.app.yaml` (new) with both files; `Dockerfile.dockerignore`. The container tests run in a copy of the repository. [16]
9. **Documents:** the README, `docs/`, the sentences that name a file, the spec of part 2. Then all tests, those of the container too.
