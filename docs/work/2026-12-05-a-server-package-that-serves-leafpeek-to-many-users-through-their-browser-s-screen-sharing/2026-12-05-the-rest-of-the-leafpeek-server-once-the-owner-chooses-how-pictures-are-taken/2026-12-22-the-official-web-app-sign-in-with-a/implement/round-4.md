# Round 4: the findings of the security review

It answers no rejection. Same branch and worktree, with `origin/main` merged. Paths are inside `official-web-app/`.

## What was done

- **The documents promised too much.** The spec, `docs/design.md`, the README, `.env.example` and the pattern of `.env.development.local` now say: never forward this port or put a tunnel
  in front of it, since strangers could then sign in as anybody.
- **Requests that say they were forwarded are refused** while the setting is on (`app/only-ours.ts`): those with `X-Forwarded-*`, `Forwarded`, `X-Real-IP` or `Via`, pages and the
  WebSocket of the development tools alike. A plain forward, and a proxy that adds no header, still let strangers in; nothing cheap refuses those.
- **A leftover plain `.env` stops Docker.** `compose.yaml` stops when one of the two secrets or of Discord's two values is known before the settings files are read, and names it.
- **Three tests for rules that had none:** the route without the setting in `npm run dev`, the check in `signInByName`, and the address on which `openRun` listens.

## A rule that changed

Compose cannot tell a plain `.env` from the environment. So in Docker those four settings no longer come from the environment, but from `.env.production.local` alone. For the domain and the
network the environment still wins.

## Tests

- `npm test`: 156 passed, and the type check. `npm run test:full`: database 322 passed, browser 11 passed. `npm run test:container`, whole: 48 passed.
- `test_official_web_app_apart`: 5 passed. `check-rules`: nothing found. `tcw validate`: 0 errors.
- **Broken once, each noticed by its new test:** the route given without the setting; the check in `signInByName` gone; `openRun` listening on all addresses, in three ways; the headers not
  looked at, for requests and for the WebSocket; the stop in `compose.yaml` gone, where the app then started with the leftover `.env`.

## Known

- A plain `.env` that holds only `LEAFPEEK_DOMAIN` or `LEAFPEEK_NETWORK` still wins without a word. It leaves no old secret in use.
- No real tunnel was tried: the tests send the headers themselves.
