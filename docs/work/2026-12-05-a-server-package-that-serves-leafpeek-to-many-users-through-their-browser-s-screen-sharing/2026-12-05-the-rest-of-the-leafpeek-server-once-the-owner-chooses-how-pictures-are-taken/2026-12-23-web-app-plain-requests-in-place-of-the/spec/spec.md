# Spec: plain requests in place of the WebSocket

"News" is what an open page wants to know from the server: which account this browser is signed in with, or that nobody is, and which version the site has.
All paths below are in `official-web-app/`.

## Capability changes

| | Capability | What changes |
|---|---|---|
| changed | `official-web-app/sign-in` | "Every open page goes to the sign-in page within 5 seconds" becomes: other tabs of the same browser at once; other computers when their page asks next, after 5 minutes at most while it is open and awake. The server refuses the ended sign-in at once, as before. |

## Problem

- **A second program runs only to hold WebSockets** (`session/`, 248 lines). It asks the database every 2 seconds (`session/look.ts:9`), and needs a port, a setting, a rule in the `Caddyfile`, a health check and a stop of its own.
- **An open page learns three things from it:** that its session ended, that another account is signed in, and that the site has a new version. None of them needs an answer within seconds.
- **A renewal's late answer can replace the cookie of a newer sign-in,** since `/session/renew` sends the cookie again (`shared/sign-in.ts:296-302`). The item "a late answer cannot change another account's cookie" describes it.

## Goals

- The WebSocket, its program, its setting and the packages `ws` and `@types/ws` are gone. The container runs one program.
- An open page learns the same three things by small requests, asked only when there is a reason.
- Tabs of one browser tell each other at once.
- No answer to a renewal can change a cookie.

## Non-goals

- Settings, history and the number at which an account's data stand. Those items add their own fields to the news.
- A sign-out's late answer, which can still clear a newer cookie. It stays with the item about late answers.
- Limits on requests (an item of its own), and any new sentence for an open page while the server is away: as today it shows none, and a page that is loaded then says so.
- Pages of the version before, which find no WebSocket after the update. The site is not public.

## Design

### The news

- **One shape:** `{"account": <the account's mark, or null for nobody>, "version": <the site's version>}`.
- **It is a header, `leafpeek-news`, on any answer,** whatever its status or body. So one function, `readNews(answer)`, takes it from the answer to any request, also from later ones for settings and history.
- **No header means that nothing was learned.** The database is away (503), the proxy answers for a server that is down (502), or there is no answer. Only `"account": null` says "nobody", so nothing else can sign a page out.
- **Pages of the version before stay readable,** as with the messages of before: a field never changes its meaning, and an unknown one is passed over.

### The addresses

| Address | What it does | Its answer |
|---|---|---|
| `POST /news` (new) | Reads the session with `currentPlayer`. Renews nothing and sets no cookie. | 204, or 401 for nobody, each with the news; 503 while the database is away; 403 for another site's page |
| `POST /session/renew` (stays) | Renews the session in the database when a day has passed. **It sets no cookie any more.** | the same |

**Why POST for a question:** a browser names the asking page in `Origin` with each POST, no cache keeps the answer, and no link, picture or script of another site can ask. All answers already carry `Cache-Control: no-store` (`next.config.mjs:15`).

**Why the renewal needs no cookie:** the cookie holds only a random token, and the database alone decides how long it counts. So the cookie gets 90 days at the sign-in, the longest that a session can live
(`0001-accounts.sql:62`), and a renewal changes only the row. The sign-in still ends 7 days after the last visit. After that a worthless cookie may stay in the browser until its 90 days are over.

### When a page asks

| When | What it asks |
|---|---|
| It opens | `/session/renew`, whose answer carries the news. So opening takes one request, not two. |
| 5 minutes after the last answer | `/news`; once a day has passed since the last renewal, `/session/renew` in its place |
| The player comes back to the tab, or the browser is online again | the same, at once |
| Another tab names another account, or nobody | the same, at once |
| No news came | again after 1 second, then after twice as long each time, up to 60 |

- **One question at a time.** A new one takes the place of one that is under way, whose answer may be from before the computer slept. A question without an answer is given up after 10 seconds.
- **When the news names another account or nobody,** the page goes to `/sign-in`, which leads on to `/` when somebody is signed in. This is as today.
- **A page that comes back after more than 10 minutes without a question** (a tab that the browser froze, a computer that slept) is covered: it shows nothing until good news come, or until nobody could say for 10 seconds.
  After 5 minutes would be too soon: a hidden page that is well can take 6 between two questions.
- A hidden page asks every 5 minutes too. Browsers slow its clock to one look a minute, so it can be 6.

### Tabs of one browser

- **Each page tells the other tabs once, when it opens,** whom the server drew it for: an account's mark, or nobody. It uses a `BroadcastChannel`, which reaches only pages of the same site in the same browser.
- **A tab that hears of somebody else asks the server** and does not take the other tab's word, which may be old. The sign-in page loads itself anew, and the server leads it on.
- A page that says that the database is away tells nothing.

### The guards of the WebSocket's opening

| Guard today (`session/sockets.ts`) | At `/news` |
|---|---|
| Only our own pages: `Origin` (line 86) | the same function, `isOurOrigin` |
| Signature, planted cookies, expired and ended sessions, an account being deleted | `currentPlayer`, as before |
| No opening while the sessions cannot be read; 1 second for the check | 503 without news. The limits are those of every page, 5 seconds for each question to the database |
| At most 1 KB a message | not needed: the body is never read |
| A WebSocket closed at most 5 seconds after its session's end | not needed: nothing stays open, and each request looks the session up |
| Requests made to fill the log or keep a connection (`app/only-ours.ts`) | hold for every address of Next.js |
| With sign-in by name: only this computer, only our `Host` | the same file, for every address |

### One program

- `container/start.ts` prepares as today, then runs Next.js, stops it within 7 seconds, and ends with its code. `container/health.ts` asks it alone.
- `npm run dev` runs Next.js alone, on one port.
- `/ws` is an unknown address.

## Acceptance criteria

1. `git grep -niE "session program|websocket|/ws\b|3001|LEAFPEEK_SESSION_ADDRESS"` in `official-web-app/` finds only what is about WebSockets that are refused, or not ours: Next.js's development tools, the reader's policy, and the lock file's other packages.
2. `package.json` names neither `ws` nor `@types/ws`, in a commit that changes nothing but the two package files.
3. `POST /news` answers as in the table above for: signed in, nobody, expired, signed out, account being deleted, planted and forged cookies, another origin or none, the database away, silent and back. It sets no cookie and changes no row of a good session.
4. No answer of `/session/renew` holds a `Set-Cookie`, whether the session is due, ended or gone. In a browser, an answer that is held back until another account has signed in leaves that account's cookie as it is.
5. With a clock that the test moves: every line of "When a page asks", with its seconds.
6. In a browser: signing out in one tab, and signing in with another account, reach the other tabs without that clock being moved. A 502, a 503 and no answer sign nobody out.
7. In a browser: a page that comes back after hours, whose browser meanwhile belongs to another account, does not show the first account's page before the answer.
8. The container starts one program, is healthy only while it is, stops in under 10 seconds, and starts again when the program ends.

## Risks

- **A page elsewhere shows its account for up to 5 minutes after "Sign out everywhere".** The owner decided so. It can do nothing there, since the server refuses it.
- **The cookie outlives the sign-in in the browser's store,** by up to 83 days. It opens nothing, but the privacy notice must say it.
- **Sign-ins from before this change** have a cookie of 7 days, which nothing renews. They end within 7 days. The site is not public.
- **Many players behind one slow database** share Next.js's 10 connections with the pages. A question is one read by key; a flood is for the item about limits.

## QA plan

For the item's comments; written here since this agent posts none.

- **QA plan**
- **Signing out:** open the app in two tabs and sign out in one. The other goes to the sign-in page at once.
- **Another account:** with `npm run dev` and names, sign out as "ann" in one tab and sign in as "bob". The other tab shows Bob.
- **Another computer or browser:** sign in to one account in two browsers, and press "Sign out everywhere" in one. The other goes to the sign-in page when its tab is opened again, or after 5 minutes.
- **The server stops:** stop it while a page is open. The page stays and its parts still open. Start it: nothing needs to be loaded again.
- **Needed:** Docker or Postgres, and two browsers. **Not tested:** a computer that sleeps for hours, and Safari.
