# Plan: plain requests in place of the WebSocket

Paths are in `official-web-app/`. Steps 1 to 4 and 6 are one commit: the browser tests need the page and the server of the same kind, so nothing in between passes `npm run test:full`. Step 5 is a commit of its own. Each new test is seen failing first.

## Step 1: a renewal sets no cookie (criterion 4)

- `shared/sign-in.ts`: the cookie of a finished sign-in gets `Max-Age` of 90 days (`finishSignIn`, `signInByName`). `readSession` gives the player alone, so `renewSession` does too.
- `app/session/renew/route.ts`: no `Set-Cookie`.
- Tests: `test/database/sign-out.test.ts` (a due, an ended and an expired session), `test/database/sign-in.test.ts` (90 days), `test/browser/pages.test.ts` (a page's opening moves the row's end).

## Step 2: the news (criterion 3)

- `shared/news.ts` (new): the type `News`, `newsHeader(news)`, `readNews(answer)`. A page takes it in, so it imports nothing of the server's.
- `app/answer-who.ts` (new): the answer of both addresses: `Origin`, the player, the status and the news.
- `app/news/route.ts` (new) and `app/session/renew/route.ts` use it. The header `leafpeek-account` goes, once step 3 has replaced its reader.
- Tests: `test/plain/news.test.ts` (new; word for word, unknown fields, what is no news), `test/database/news.test.ts` (new; every case of criterion 3), `test/database/attack.test.ts` (its list of routes), `test/database/database-away.test.ts`.

## Step 3: the page asks (criteria 5, 6, 7)

- `app/(player)/follow-news.ts` (new) in place of `stay-connected.ts`; `app/tabs.ts` (new): the `BroadcastChannel`; `app/sign-in/Tabs.tsx` (new) for the sign-in page.
- `app/(player)/Shell.tsx` and `page.tsx`: no `address`; covering the page. `app/sign-in/page.tsx`: tells the tabs when nobody is signed in.
- Tests: `test/plain/follow-news.test.ts` and `test/plain/tabs.test.ts` (new) with a clock and answers of the test's own; `test/browser/`: `accounts`, `versions`, `without-server`, `pages`, `dev`, with `connected` of `chromium.ts` replaced by waiting for an answer with news. `front.ts` can hold an answer back.

## Step 4: one program (criteria 1, 8)

- **Gone:** `session/`, `shared/messages.ts`, `openConnection` and the limit of `ourDatabase` (`shared/database.ts`), `sessionAddress` (`shared/settings.ts`), the facts `status` and `port` (`shared/log.ts`), and the tests `look`, `session-program`, `messages` and `test/session.ts`. `cookieOf` moves to `test/visitor.ts`.
- **Changed:** `container/start.ts`, `container/health.ts`, `scripts/dev.ts`, `Dockerfile` (`mv`, `CMD`), `Caddyfile`, `compose.app.yaml` where it speaks of programs, `.env.example`, and comments that speak of two programs.
- **Tests:** `start`, `health`, `logs`, `name-off`, `name-sign-in`, `attack`, `settings`, `settings-files`, `imports`, and in `test/container/`: `app.ts`, `headers.mjs`, `compose`, `other-user`. Next.js's development WebSocket is tried without the package `ws`, by a plain request that asks for the upgrade.

## Step 5: the packages (criterion 2), a commit of its own

- `package.json`, `package-lock.json`: without `ws` and `@types/ws`. The lock file is written by `npm uninstall --package-lock-only`, which installs nothing.

## Step 6: Documentation Sync

- `docs/design.md` (programs, pages, name sign-in, container, new versions), `docs/development.md`, `README.md` of the app. A mention of `/ws` in the library's own documents is about other WebSockets and stays.
- `docs/capabilities/official-web-app/sign-in/description.md`.
- No release note: the site is not public, so no player notices. No other entry of `tcw work docs` fires.

## Verification

- `npm test`, `npm run test:full`, `npm run test:container`, and `tests/test_official_web_app_apart.py`.
- The search of criterion 1, over the whole repository.
- **Not checked by tests:** a computer that really sleeps, and browsers other than Chromium. A tab that was frozen is played by moving the page's clock while it is hidden.
