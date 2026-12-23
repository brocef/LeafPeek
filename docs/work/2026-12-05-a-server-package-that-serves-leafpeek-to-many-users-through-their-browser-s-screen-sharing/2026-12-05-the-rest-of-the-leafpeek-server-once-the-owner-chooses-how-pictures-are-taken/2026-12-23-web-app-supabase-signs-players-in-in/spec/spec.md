# Spec: Supabase signs players in, in place of Better Auth

"Sign-in program" is Supabase's open source program that does the signing in, [`supabase/auth`](https://github.com/supabase/auth). The official site uses the one that Supabase runs.
A "pass" is its access token: a signed text that names the player and counts for an hour. Paths are in `official-web-app/`, as they stand on the branch `plain-requests`.
"Tried" means: tried on 2026-12-23 with version 2.200.0 of the program, Postgres 18.7 and a made-up Discord, in Docker.

## What the owner has decided (2026-12-23)

- **Supabase's ready-made Discord sign-in, with the e-mail address:** "I also want to do the first. The more that we do with Vercel and Supabase, the better."
- **So the rule of this spec:** what Supabase or Vercel does well enough is theirs. A part of our own stays only where it prevents a real harm, and section 9 names that harm. **Our server stays between the page and Supabase,** and the cookies stay HttpOnly.

## Capability changes

| | Capability | What changes |
|---|---|---|
| changed | `official-web-app/sign-in` | Discord tells the app the player's e-mail address too, and it must be confirmed there. "A sign-in lasts 7 days from my last visit, and 90 days at the longest" becomes "until I sign out" |

## Problem

- **We manage a sign-in of our own:** 343 lines around a library (`shared/sign-in.ts`), four tables, a secret, 21 packages, and about 1,900 lines of tests. The official site has Supabase anyway, which signs players in, keeps their sessions and limits requests.

## Goals

- Better Auth, its four tables and the app's own secret are gone. No table of ours holds a player or a session.
- Players sign in and out as before. The server refuses an ended sign-in at once.
- The same code runs on Vercel with Supabase, in Docker, and with `npm run dev` without an account anywhere. A short failure at Supabase signs nobody out.

## Non-goals

- Putting the site up, its settings at Supabase and Vercel, backups there, and the app's own database role: child 33. Deleting an account (child 15), limits of our own (child 12), and keeping accounts of before: the site is not open.

## Design

### In short

| | Question | Answer |
|---|---|---|
| 1 | The system on one computer | The sign-in program beside our Postgres: one container more |
| 2 | Signing in by a name | E-mail and password of the sign-in program, both made up by the server; only there, never in a build |
| 3 | The e-mail address | Asked for and kept by Supabase; the app itself never uses it |
| 4 | Sign out everywhere | The server asks Supabase at each request (`getUser`) |
| 5 | Cookies | HttpOnly and `__Host-`, two options of Supabase's library |
| 6 | Renewal | Supabase's own way: `proxy.ts` renews when a request comes. `/session/renew` and the page's clock go |

| The parent needs | It gets |
|---|---|
| An account id that never changes | `auth.users.id`. A new name or address at Discord keeps it, a new account gets another (tried) |
| A check at each request, in the transaction of its work | At each request yes, but just before the transaction (section 4 says why) |
| Supabase's limits see the player's address | Yes, section 8 |
| What Supabase keeps besides is emptied or named | Named in the notice, section 7 |
| How long a sign-in lasts | Until signing out. 7 and 90 days go, section 8 |

### 1. The system on one computer

| | Programs | Size | For a person who hosts a copy |
|---|---|---|---|
| **Supabase's command line tool** | about 10 containers | about 8 GB of images | not possible: "[never expose your local development stack publicly](https://supabase.com/docs/guides/local-development)". A second set-up would be needed |
| **Supabase's own Docker files** | 11 services | as above | about 70 settings; most programs unused |
| **The sign-in program alone (chosen)** | **1** beside Postgres | 92 MB, 12 MB of memory (tried) | the same four values as today, and another redirect address at Discord |

- **In Docker** `compose.app.yaml` gets the service `auth`. The proxy lets one address of it through, `/auth/v1/callback`, where Discord sends the browser back. All else of it stays inside.
- `LEAFPEEK_SECRET` signs its passes, so the four values stay the same. The app itself needs no secret any more.
- **`npm run dev`** starts Postgres and the sign-in program from `compose.dev.yaml`, open to this computer only, and stops them at its end. So a developer needs Docker, and no Postgres of their own.
- The program's own steps ask for a database user `postgres` (tried: without it, it ends). So that is the user's name in Docker too, as at Supabase, on a new volume.

### 2. Signing in by a name alone

- The server makes the account `<name>@name.invalid` by the administrator's call (`createUser` with `email_confirm`), whose failure it ignores, and then signs in with a fixed password. Tried: the same name is the same account, also when several come at once. Supabase's guest sign-in does not fit, since [it makes a new account each time](https://supabase.com/docs/guides/auth/auth-anonymous).
- **It can never be on in the cloud,** by two locks of ours and one at Supabase:
  1. The route ends in `.dev.ts`, so no build holds it. The setting stops every program that `npm run dev` did not start (`shared/settings.ts`, `shared/development.ts`), and now also when `SUPABASE_URL` is not on `localhost`.
  2. The server takes only players who came by Discord, unless the setting is on. It reads that from `app_metadata.provider`, which [players cannot change](https://supabase.com/docs/guides/auth/managing-user-data).
  3. Sign-in by e-mail is switched off at Supabase and in `compose.app.yaml`.

### 3. One sign-in

1. **The button** sends `POST /sign-in/start`. The server calls `signInWithOAuth`, opens the address that it gives by itself, without following it, and sends the browser to Discord's page that the answer names. This is needed, since in Docker the browser cannot reach the sign-in program.
2. **Discord** sends the browser to Supabase's address, and Supabase to `/sign-in/end` with a code or an error.
3. **`/sign-in/end`** calls `exchangeCodeForSession`. The code works only with the cookie of the browser that began, and once (both tried).

- **What a player sees:** Discord's page says that LeafPeek gets the e-mail address, and that they go on to `<project>.supabase.co`. An address of our own there costs $35 a month ([Pro](https://supabase.com/pricing) and a [custom domain](https://supabase.com/docs/guides/platform/custom-domains)). In Docker it is the host's own domain.
- **Without a confirmed address nobody gets in.** The sign-in page then says: **"LeafPeek needs an e-mail address that you confirmed at Discord. In Discord, open User Settings, then My Account. Add your address there, or confirm it with the e-mail that Discord sends you. Then sign in here again."** Tried: afterwards the sign-in works. No mail comes from us, since Supabase's own mail service [writes to the project's team alone](https://supabase.com/docs/guides/auth/auth-smtp).
- **Other sentences:** `cancelled`, `expired`, `failed` and `database` ("The sign-in is not answering. Try again in a minute.") stay. `refused`, `setup`, `discord` and `deleting` go: Supabase alone knows these causes, and writes them into its own log.

| What `/sign-in/end` gets (all tried), looked at in this order | Sentence |
|---|---|
| `error_code` is `email_address_not_authorized` (official site), `provider_email_needs_verification` or `over_email_send_rate_limit` (Docker) | the one above |
| `error_description` is `Error getting user email from external provider`: no address at all. Its code, `unexpected_failure`, says nothing | the one above |
| `error` is `access_denied` without a code | `cancelled` |
| the exchange is refused with `bad_code_verifier` or a code that begins with `flow_state_` | `expired` |
| Supabase does not answer | `database` |
| anything else | `failed` |

### 4. Who asks, and "Sign out everywhere"

- **`currentPlayer` calls `getUser()`.** "[The only way to detect that a session ended](https://supabase.com/docs/guides/auth/server-side/advanced-guide)" is this. Tried: after a sign-out the next question is answered `session_not_found`, though the pass still counts; so it is after the account is deleted.
- **Cost:** one request to Supabase for each of ours, 20 to 40 ms here. A page asks 12 times an hour. The program [sets no limit](https://github.com/supabase/auth/blob/master/internal/api/api.go) on this question.
- **Not in the transaction of the request's work, as the parent asks.** A request that is under way while the player signs out is still carried out, as if it had come a moment earlier. Nothing can be stored for a deleted account: our tables point to `auth.users`, so Postgres refuses it. The other way, a look into `auth.sessions`, was tried. It needs a function of our own over tables that "[may change at any time](https://supabase.com/docs/guides/auth/managing-user-data)", and without it everybody seems signed out.
- **A failure is "away", never "nobody".** Only the answers 401 and 403, or no cookie, mean that nobody is signed in.
- **"Sign out"** is `signOut({ scope: "local" })`, **"everywhere"** `"global"`. The library does the first in this browser also while Supabase is away. The second then says "You are still signed in", as today.
- **The form's mark stays:** a page of another account signs nobody out. It is the account's id itself from now on, which opens nothing. So `shared/mark.ts` and the secret go.

### 5. Cookies

- **What a script on our page could do without HttpOnly:** read pass and renewal token, send them away, and be the player elsewhere until "Sign out everywhere". Our policy does not yet say where scripts may come from or send to. With HttpOnly it can act only while the page is open. It is also the second wall if a player's plugin gets out of its closed frame, which has no cookies.
- Supabase calls it "[not necessary](https://supabase.com/docs/guides/auth/server-side/advanced-guide)" because its browser library needs the tokens, and "[possible](https://supabase.com/docs/guides/auth/sessions)" where the server does everything. **We never load that library in a page,** so it costs one option. The name `__Host-leafpeek` is another, and keeps out cookies of neighbouring hosts.

### 6. Renewal

- **`proxy.ts`, as [Supabase's guide](https://supabase.com/docs/guides/auth/server-side/creating-a-client) has it,** runs before our pages and addresses, and calls `getClaims()`. When the pass has less than 90 seconds left, it is renewed and the answer brings the new cookie. That is once an hour while a page is open. **`/session/renew` goes,** and so does the daily renewal in `app/(player)/follow-news.ts`. An open page asks `/news` alone.
- **Two tabs at once** get the same new pass (tried): Supabase allows an old token [for 10 seconds, and the last one before](https://supabase.com/docs/guides/auth/sessions).
- **A late answer** can put back only a session that has been signed out, since nobody signs in while signed in. The server refuses it, so the browser is never the wrong account; at worst the player signs in again. In practice it does not arrive: a tab gives up its question when another tab signs out (`follow-news.ts`, `ask`). The item about late answers can then be closed.

**When Supabase is away** pages say that the sign-in is not answering, and nobody is signed out: the library tries again for up to 30 seconds and keeps the cookie. An open page gives its question up earlier by itself (`follow-news.ts`, `LIMIT`).
Two answers the library does take for an end: 429 (too many requests) and [540 (project paused)](https://supabase.com/docs/guides/platform/http-status-codes). Whose pass has run out then signs in again, with one press. Their data are safe, so nothing of ours stands against it.

### 7. Our tables, and what the notice must say

- **A new migration drops all four tables** and their function. `getUser` gives name and picture. The first table that belongs to a player comes with child 11: `references auth.users (id) on delete cascade`, the one column that Supabase promises to keep.
- **Deleting an account** is deleting its row in `auth.users`. Identity, sessions and our rows go with it (tried for the first two), and its sessions are refused at once.
- **A backup must hold `auth.users` and `auth.identities`** beside our tables. Without them the same player would get a new id and lose everything. In Docker the README's block already saves the whole database; going back then empties `auth.sessions`.

| Supabase keeps | Where | Until |
|---|---|---|
| **The e-mail address,** that of the first sign-in and that of the last | `auth.users`, `auth.identities`, backups, the sign-in's cookie; for a day in Supabase's own log | the account is deleted |
| Discord's id, the name, the picture's address | the same | the same |
| The internet address of each sign-in, only on the official site | `auth.sessions` | signing out, or the account is deleted |

- **What for:** the address is Supabase's own mark of a person. LeafPeek shows it nowhere and writes to nobody. Discord, Supabase and Vercel see it; in Vercel's log it stands for an hour if it was not confirmed, since Supabase then names it in the link to `/sign-in/end`. Child 16 writes the notice from this.

### 8. Limits

| Supabase's limit | What it means here |
|---|---|
| [Paused after a week with little use](https://supabase.com/docs/guides/platform/free-project-pausing) | nobody can sign in until the owner starts it by hand; two e-mails tell |
| [1,800 sign-ins and renewals an hour, 30 at once](https://supabase.com/docs/guides/auth/rate-limits), for each internet address | [Supabase's own way](https://supabase.com/docs/guides/auth/rate-limits/ip-forwarding): one switch, and one header with the player's address. In Docker the program limits nothing, and no address is sent |
| Time limits on sessions [only from $25 a month](https://supabase.com/docs/guides/auth/sessions) | none until then. A sign-in forgotten on a borrowed computer lasts until "Sign out everywhere". It opens no password and no payment. With that plan the owner turns on "Inactivity timeout", without a change of ours |

### 9. What stays ours, and what goes

| Stays | The harm without it |
|---|---|
| The player's address in one header | All players share the limit of our server's address. One stranger, or about 1,800 open pages, would shut everybody out |
| HttpOnly and the name `__Host-` | A script on our page could take the sign-in away with it, and a neighbouring host could plant one |
| Name accounts count only in development | Anybody could be anybody |
| "Away" is not "nobody"; logs without names, addresses and tokens | A short failure would end reading in every open page; the log would give players away |
| `/auth/v1` taken off the address in Docker | Nothing would work there: at Supabase their gateway does it |
| `isOurOrigin`, `app/only-ours.ts`, `shared/development.ts` | They guard more than the sign-in, later the disk (child 25), and do not change |

| Goes | Because |
|---|---|
| An attempt belongs to one browser, counts once and for minutes; signed cookies; cookies picked out by hand; sign-ins at the same moment | Supabase and Next.js do it |
| 15 seconds for Discord, causes told apart; made-up addresses; an account that is being deleted; settings named `BETTER_AUTH_…` | they served Better Auth |
| No token of Discord's is stored | Supabase [does not store it](https://supabase.com/docs/guides/auth/social-sign-in) but for the moments of a sign-in. It lies in the HttpOnly cookie for the first hour, and can only read who the player is |
| No internet address with a session; 7 and 90 days | sections 7 and 8 |
| Planned at first: 429 and 540 turned into 503; a limit of 4 seconds; the oldest version for each migration; closing each table at every run of `migrate.ts` | Section 6: no real harm in the first two. The others are child 33's: no table of ours holds a player yet, no version runs beside another, and the owner switches "Enable Data API" off |

### 10. Tests

- **The real sign-in program runs in the tests,** once for each run, with Postgres and a made-up `discord.com` whose certificate only it trusts. So a new version of it is tested by the same run, and `test:full` needs Docker and no own Postgres.
- **Gone with what Supabase answers for:** failures of Discord one by one, attempts too old or used at once, columns that stay empty, days of a session, renewals at once, planted and forged cookies but one of each. **Roughly:** of about 1,900 lines of tests 1,000 go and 250 come; of the app's code 400 go and 180 come; of the packages 21 go and 11 come.

### For child 33, and for the parent's spec

- **The switches at Supabase,** with their values, stand at the end of the plan. The app gets `SUPABASE_URL` and `SUPABASE_SECRET_KEY`; no key goes to a browser.
- **Child 33 also takes** criterion 54 as a whole, and says for each migration which version can still run on it.
- **The parent's spec changes:** section 5 and criterion 46 ("news" may set a cookie, once an hour, and `/session/renew` is gone), section 1 (section 7's table; sessions last until signing out), section 16 (the check stands before the transaction).

## Acceptance criteria

1. `git grep -niE "better.?auth"` in `official-web-app/` finds only `0001-accounts.sql` and the history in `docs/design.md`. The package files change in commits of their own.
2. The button leads to `discord.com` with the scopes `email identify`. After agreeing, the player is on `/` with their name. A second sign-in, also with a changed name and address, is the same account with the new name. No page and no answer to a page's script holds the e-mail address.
3. A player without an address, and one whose address is not confirmed, each get section 3's sentence, also at the second try at once, and no session. Once it is confirmed they get in. The page's address does not hold theirs.
4. **An address of another player that is not confirmed opens nothing,** with the settings of `compose.app.yaml` too.
5. Every cookie is named `__Host-leafpeek…` and is `HttpOnly; Secure; SameSite=Lax; Path=/`. In a browser `document.cookie` is empty.
6. Cancelling, a code used twice, another browser's code and a made-up error each lead to `/sign-in` with a sentence of ours, and make no session.
7. After "Sign out" the old cookie, and after "Sign out everywhere" each cookie of the account, gets news with `"account": null` at the next request, within the pass's hour. Other accounts stay signed in.
8. With Supabase answering 500 or 503, or refusing connections, `/news` answers 503 without news and no cookie changes. Afterwards the player is signed in as before.
9. With an expired pass, a page and `/news` each bring a new cookie. With a good pass no answer sets a cookie. In a browser: an answer to `/news` that is held back until another account has signed in leaves that account signed in.
10. An account made with e-mail and password at the sign-in program itself is nobody to the app when names are off. By names, the same name is the same account. A build has no such route, and refuses the setting; `npm run dev` does so when `SUPABASE_URL` is not on `localhost`.
11. With Docker, the README's steps lead to a sign-in. From outside `/auth/v1/callback` is the only address of the sign-in program that is not 404. After the README's update and its going back, the same Discord player has the same account id, and everybody is signed out.
12. With an `https:` address of Supabase each question carries the player's address in `sb-forwarded-for`, with an `http:` one none does.
13. No output of the app or, in Docker, of the sign-in program holds a cookie, code, token, id, name or e-mail address.

## Risks

- **"Confirm email" at Supabase must stay on.** With it off, a stranger who types another player's address at Discord without confirming it gets into that player's account (tried). It stands first in the plan's list, and criterion 4 holds it for Docker.
- **Supabase joins accounts by a confirmed address.** Who takes over an address at Discord that a player gave up gets that player's account (tried). That is Supabase's rule, as with any "forgotten password", and is left as it is.
- **The secret key can do everything at Supabase.** It stands in the server's settings alone, and a test finds it in no file for the browser.
- **One text of Supabase's is compared word for word** (section 3's second row). If it changes, that player reads "Sign-in did not work", and a test with the new version fails.

## QA plan

- **QA plan**
- **By name:** `npm run dev`, sign in as "ann", sign out, sign in as "ann" again: the same account.
- **With Discord:** in Docker, sign in. Discord's page names the e-mail address. Cancel once: the page says so. Sign out and in again. If you have a Discord account without a confirmed address, the page says what to do.
- **Everywhere:** sign in in two browsers and press "Sign out everywhere" in one. The other goes to the sign-in page when its tab is opened again. Without that, you are still signed in the next day.
- **Supabase away:** stop the container `auth` and load the page: it says that the sign-in is not answering. Start it: you are signed in.
- **Needed:** Docker, two browsers, a Discord application. **Not tested:** the official site, which comes with child 33.
