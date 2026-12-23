# Spec: Supabase signs players in, in place of Better Auth

"Sign-in program" is Supabase's open source program that does the signing in, [`supabase/auth`](https://github.com/supabase/auth). The official site uses the one that Supabase runs.
A "pass" is its access token: a signed text that names the player and counts for an hour. Paths are in `official-web-app/`, as they stand on the branch `plain-requests`.
"Tried" means: tried on 2026-12-23 with version 2.200.0 of the program, Postgres 18.7 and a made-up Discord, in Docker.

## Question for the owner

**Shall LeafPeek know players' e-mail addresses?** Supabase's ready-made Discord sign-in [always asks for them](https://github.com/supabase/auth/blob/master/internal/api/provider/discord.go) (`"email", "identify"`; scopes can only be added) and stores them. It must be decided before the site opens: a later change gives every player a new account.

| | A. Without the address (**recommended**) | B. Supabase's ready-made way |
|---|---|---|
| **What it is** | Discord entered by hand as a [custom provider](https://supabase.com/docs/guides/auth/custom-oauth-providers) with `email_optional`; the free plan allows 3 | "Discord" switched on |
| **To set up** | about 8 fields, once. In Docker one database statement | 2 fields. In Docker 4 settings |
| **Players** | Discord asks them for name and picture only | Discord asks for the address too. Those without a confirmed one [are turned away](https://github.com/supabase/auth/blob/master/internal/api/external.go) |
| **To look after** | Discord's own pages do not describe the answer that this rests on; [others do](https://docs.discord.food/topics/oauth2) | Addresses in the database, in backups, in the privacy notice |

A was tried and stores no address, but against a made-up Discord. So plan step 2 asks the real one, which needs the owner's Discord application for ten minutes. If it fails, B is one word in the code.

## Capability changes

| | Capability | What changes |
|---|---|---|
| changed | `official-web-app/sign-in` | "A sign-in lasts 7 days from my last visit, and 90 days at the longest" becomes "until I sign out". |

## Problem

- **We manage a sign-in of our own:** 343 lines around a library (`shared/sign-in.ts`), four tables, a secret, 21 packages, and about 1,900 lines of tests.
- The official site has Supabase anyway, which signs players in, keeps their sessions and limits requests.

## Goals

- Better Auth, its four tables and the app's own secret are gone. No table of ours holds a player or a session.
- Players sign in and out as before. The server refuses an ended sign-in at once.
- The same code runs on Vercel with Supabase, in Docker, and with `npm run dev` without an account anywhere. A failure at Supabase signs nobody out.

## Non-goals

- Putting the site up, its settings at Supabase and Vercel, backups there, and the app's own database role: child 33. The list below is for it.
- Deleting an account (child 15), limits of our own (child 12), and keeping accounts of before: the site is not open.

## Design

### Recommendations in short

| | Question | Answer |
|---|---|---|
| 1 | The system on one computer | The sign-in program beside our Postgres: one container more |
| 2 | Signing in by a name | E-mail and password of the sign-in program, both made up by the server; only there, never in a build |
| 3 | The e-mail address | Not asked for (question above) |
| 4 | Sign out everywhere | The server asks Supabase at each request (`getUser`) |
| 5 | Cookies | HttpOnly and `__Host-`, two options of Supabase's library |
| 6 | Renewal | Supabase's own way: `proxy.ts` renews when a request comes. `/session/renew` and the page's clock go |

### 1. The system on one computer

| | Programs | Size | For a person who hosts a copy |
|---|---|---|---|
| **Supabase's command line tool** | about 10 containers | about 8 GB of images | not possible: "[never expose your local development stack publicly](https://supabase.com/docs/guides/local-development)". A second set-up would be needed |
| **Supabase's own Docker files** | 11 services | as above | about 70 settings; most programs unused |
| **The sign-in program alone (chosen)** | **1** beside Postgres | 92 MB, 12 MB of memory (tried) | the same four values as today, and another redirect address at Discord |
| A sign-in of our own for one computer | 0 | – | two ways to keep a session: more to manage |

- **In Docker** `compose.app.yaml` gets the service `auth`. The proxy lets one address of it through, `/auth/v1/callback`, where Discord sends the browser back. All else of it stays inside.
- `LEAFPEEK_SECRET` signs its passes, so the four values stay the same. The app itself needs no secret any more.
- **`npm run dev`** starts Postgres and the sign-in program from `compose.dev.yaml`, open to this computer only, and stops them at its end. So a developer needs Docker, and no Postgres of their own.
- The program's own steps ask for a database user `postgres` (tried: without it, it ends). So that is the user's name in Docker too, as at Supabase, on a new volume.
- Supabase's library writes `/auth/v1` before each address, which Supabase's gateway takes away. For an address with `http:` our `fetch` does so.

### 2. Signing in by a name alone

- The server signs up `<name>@name.invalid` with a fixed password and, when that account is there, signs in to it: `signUp` and `signInWithPassword`. Tried: the same name is the same account. Supabase's guest sign-in does not fit, since [it makes a new account each time](https://supabase.com/docs/guides/auth/auth-anonymous).
- **It can never be on in the cloud,** by two locks of ours and one at Supabase:
  1. The route ends in `.dev.ts`, so no build holds it. The setting stops every program that `npm run dev` did not start (`shared/settings.ts`, `shared/development.ts`), and now also when `SUPABASE_URL` is not on `localhost`.
  2. The server takes only players who came by Discord, unless the setting is on. It reads that from `app_metadata.provider`, which [players cannot change](https://supabase.com/docs/guides/auth/managing-user-data).
  3. Sign-in by e-mail is switched off at Supabase and in `compose.app.yaml`.

### 3. One sign-in

1. **The button** sends `POST /sign-in/start`. The server calls `signInWithOAuth` and opens the address that it gives by itself, without following it. The answer names Discord's page, and the browser is sent there.
   So a player whose sign-in cannot begin gets our sentence and no dead page, and the content policy stays as it is.
2. **Discord** sends the browser to Supabase's address, and Supabase to `/sign-in/end` with a code or an error.
3. **`/sign-in/end`** calls `exchangeCodeForSession`. The code works only with the cookie of the browser that began, and once (both tried).

**What a player sees:** Discord's page says that they go on to `<project>.supabase.co`, and that name stands in the browser for a moment. An address of our own there costs $35 a month ([Pro](https://supabase.com/pricing) and a [custom domain](https://supabase.com/docs/guides/platform/custom-domains)). In Docker it is the host's own domain.

**Sentences:** `cancelled`, `expired`, `failed` and `database` ("The sign-in is not answering. Try again in a minute.") stay. `refused`, `setup`, `discord` and `deleting` go: Supabase alone knows these causes, and writes them into its own log.

### 4. Who asks, and "Sign out everywhere"

- **`currentPlayer` calls `getUser()`.** "[The only way to detect that a session ended](https://supabase.com/docs/guides/auth/server-side/advanced-guide)" is this. Tried: after a sign-out the next question is answered `session_not_found`, though the pass still counts; so it is after the account is deleted.
- **Cost:** one request to Supabase for each of ours, 20 to 40 ms here. A page asks 12 times an hour. The program [sets no limit](https://github.com/supabase/auth/blob/master/internal/api/api.go) on this question.
- **Not chosen:** looking up `session_id` in `auth.sessions` saves that request, but reads tables that "[may change at any time](https://supabase.com/docs/guides/auth/managing-user-data)" and needs the pass checked by us as well. A short pass alone leaves an ended sign-in 5 minutes: Supabase [advises against less](https://supabase.com/docs/guides/auth/sessions).
- **"Sign out"** is `signOut({ scope: "local" })`, **"everywhere"** `"global"`. The first always works in this browser, also while Supabase is away. The second then says "You are still signed in", as today.
- **The form's mark stays:** a page of another account signs nobody out. It is the account's id itself from now on, which opens nothing. So `shared/mark.ts` and the secret go.

### 5. Cookies

- **What a script on our page could do without HttpOnly:** read pass and renewal token, send them away, and be the player elsewhere until "Sign out everywhere". Our policy does not yet say where scripts may come from or send to. With HttpOnly it can act only while the page is open.
- **Players' plugins** will run in a closed frame, which has no cookies at all. HttpOnly is the second wall, if one gets out.
- Supabase calls it "[not necessary](https://supabase.com/docs/guides/auth/server-side/advanced-guide)" because its browser library needs the tokens, and "[possible](https://supabase.com/docs/guides/auth/sessions)" where the server does everything. **We never load that library in a page,** so it costs one option. The name `__Host-leafpeek` is another, and keeps out cookies of neighbouring hosts.

### 6. Renewal

- **`proxy.ts`, as [Supabase's guide](https://supabase.com/docs/guides/auth/server-side/creating-a-client) has it,** runs before our pages and addresses, and calls `getClaims()`. When the pass has less than 90 seconds left, it is renewed and the answer brings the new cookie. That is once an hour while a page is open.
- **`/session/renew` goes,** and so does the daily renewal in `app/(player)/follow-news.ts`. An open page asks `/news` alone.
- **Two tabs at once** get the same new pass (tried): Supabase allows an old token [for 10 seconds, and the last one before](https://supabase.com/docs/guides/auth/sessions).
- **A late answer** can put back only a session that has been signed out, since nobody signs in while signed in. The server refuses it, so the browser is never the wrong account; at worst the player signs in again.
  In practice it does not arrive: a tab gives up its question when another tab signs out (`follow-news.ts`, `ask`). The item about late answers can then be closed.

**When Supabase is away or paused** nobody is signed out, and pages say that the sign-in is not answering. Two things of the library need a hand, both in `shared/sign-in.ts`:

- It takes the answers 429 (too many requests) and [540 (paused)](https://supabase.com/docs/guides/platform/http-status-codes) for a refusal, and then drops an expired pass with its cookie. Our `fetch` turns them into 503.
- It tries a renewal again for up to 30 seconds. After 4 seconds we go on with "away".

### 7. Our tables

- **A new migration drops all four tables** and the function. `getUser` gives name and picture. The first table that belongs to a player comes with child 11: `references auth.users (id) on delete cascade`, the one column that Supabase promises to keep.
- **Deleting an account** is deleting its row in `auth.users`. Identity, sessions and our rows go with it (tried for the first two), and its sessions are refused at once.
- **A backup must hold `auth.users` and `auth.identities`** beside our tables. Without them the same player would get a new id and lose everything. In Docker the README's block already saves the whole database; going back then empties `auth.sessions`.
- **Closed twice:** the Data API is [switched off](https://supabase.com/docs/guides/api/securing-your-api). And `migrate.ts` ends each run by switching on row level security for every table of ours, without a rule, and taking all rights from `anon`, `authenticated` and `service_role` where they exist. So no new table can be forgotten.
- **Each migration says the oldest version of the app that can still run on it,** and a program starts on a newer database if it is not older than that. This first one leaves none: the version before needs the dropped tables.
- What stays the same for a player over a new account (child 9 names its storage by it) is `identities[0].id`, the Discord id, or the name. Never `user_metadata`: players can change that.

### 8. Limits

| Supabase's limit | What it means here |
|---|---|
| [50,000 players a month, 500 MB, 5 GB out](https://supabase.com/pricing) | the parent's section 16 counts them; one question brings about 1 KB |
| [Paused after a week with little use](https://supabase.com/docs/guides/platform/free-project-pausing) | nobody can sign in until the owner starts it by hand; two e-mails tell |
| [1,800 sign-ins and renewals an hour, 30 at once](https://supabase.com/docs/guides/auth/rate-limits), for each internet address | they come from our server's address, so one stranger could use them up for all. Hence [the player's address is sent along](https://supabase.com/docs/guides/auth/rate-limits/ip-forwarding), which needs the secret key |
| Time limits on sessions [only from $25 a month](https://supabase.com/docs/guides/auth/sessions) | a sign-in lasts until "Sign out" |

- **So Supabase keeps the player's internet address** with each session, until it ends. The privacy notice says it. In Docker it is not sent, and the program does not log requests.

### 9. Today's guards

| Guard in `shared/sign-in.ts` | |
|---|---|
| An attempt belongs to one browser, counts once and for minutes; signed cookies; sign-ins at the same moment | **Supabase does it** |
| No address of the library is served | **Docker:** only the callback is. In the cloud Supabase's addresses are its own |
| 15 seconds for Discord, answers that come later, causes told apart | **goes:** Supabase talks to Discord |
| No token of Discord's is stored | **goes:** Supabase [does not store it](https://supabase.com/docs/guides/auth/social-sign-in), but for the moments of a sign-in. It lies in the HttpOnly cookie for the first hour, and can only read who the player is |
| No internet address with a session | **goes in the cloud,** see section 8 |
| 7 and 90 days | **goes,** see section 8 |
| An account that is being deleted; made-up e-mail addresses | **goes:** deleting is one step, and only names in development need an address |
| Cookies picked out by hand; settings named `BETTER_AUTH_…` refused | **goes:** Better Auth read names loosely; Next.js takes them as they are |
| Name accounts count only while the setting is on; a failure is no "nobody"; logs without names | **stays,** a few lines |

`isOurOrigin`, `app/only-ours.ts` and `shared/development.ts` stay as they are: they guard more than the sign-in, later the disk (child 25).

### 10. Tests

- **The real sign-in program runs in the tests,** once for each run, with Postgres and a made-up `discord.com` whose certificate only it trusts. No stand-in of ours can then differ from it, and a new version of it is tested by the same run. `test:full` therefore needs Docker, also on the Windows PC (assumption: it is there), and no longer an own Postgres.
- **Gone with what Supabase answers for:** failures of Discord one by one, attempts too old or used at once, columns that stay empty, days of a session, planted and forged cookies but one of each.
- **Roughly:** of about 1,900 lines of tests 900 go and 300 come; of the app's code 400 go and 250 come; of the packages 21 go and 11 come.

### For child 33: settings at Supabase

Data API off. Discord as decided above. E-mail, phone and guests off. Site URL and the one redirect URL `https://<domain>/sign-in/end`. Forwarding of addresses on. "Write audit logs to the database" off. The app gets `SUPABASE_URL` and `SUPABASE_SECRET_KEY`; no key goes to a browser.

### What the parent's spec must change

Section 5 and criterion 46: "news" may set a cookie, once an hour, and `/session/renew` is gone. Section 1: sessions last until signing out, and hold the internet address.

## Acceptance criteria

1. `git grep -niE "better.?auth"` in `official-web-app/` finds only `0001-accounts.sql` and the history in `docs/design.md`. The package files change in a commit of their own.
2. The button leads to `discord.com` with the scopes `openid identify` and nothing about an address. After agreeing, the player is on `/` with their name; `auth.users.email` is empty. A second sign-in is the same account, with a changed name.
3. Every cookie is named `__Host-leafpeek…` and is `HttpOnly; Secure; SameSite=Lax; Path=/`. In a browser `document.cookie` is empty.
4. Cancelling, a code used twice, another browser's code and a made-up error each lead to `/sign-in` with a sentence of ours, and make no session.
5. After "Sign out" the old cookie, and after "Sign out everywhere" each cookie of the account, gets news with `"account": null` at the next request, within the pass's hour. Other accounts stay signed in.
6. With Supabase answering 429, 500, 503, 540, refusing or silent, and with a good and an expired pass: `/news` answers 503 without news in under 10 seconds, no cookie changes, and afterwards the player is signed in as before.
7. With an expired pass, a page and `/news` each bring a new cookie; eight requests at once all name the player. With a good pass no answer sets a cookie.
8. In a browser: an answer to `/news` that is held back until another account has signed in leaves that account signed in.
9. An account made with e-mail and password at the sign-in program itself is nobody to the app when names are off.
10. By names: the same name is the same account, also eight at once. A build has no such route, and refuses the setting; `npm run dev` does so when `SUPABASE_URL` is not on `localhost`.
11. With Docker, the README's steps lead to a sign-in. From outside `/auth/v1/callback` is the only address of the sign-in program that is not 404. After the README's update and its going back, the same Discord player has the same account id, and everybody is signed out.
12. In a database with Supabase's three roles and default rights, every table of ours has row level security and none of them any right, also a table that a test adds by a migration.
13. A program starts on a database ahead of it exactly when that names it, or an older one, as the oldest.
14. No output of the app or, in Docker, of the sign-in program holds a cookie, code, token, id or name.

## Risks

- **Way A rests on an answer of Discord's that Discord does not describe.** Plan step 2 tries it first; afterwards a change there would stop new sign-ins until we switch to B, which makes new accounts.
- **Supabase away means no pages for signed-in players,** where today only our database had to be there. On the official site both are Supabase. A page that is open goes on.
- **The secret key can do everything at Supabase.** It stands in the server's settings alone, and a test finds it in no file for the browser.
- **Sessions that nobody ends stay in Supabase's table.** They are small, and child 33's daily clean-up may remove them.

## QA plan

For the item's comments; written here since this agent posts none.

- **QA plan**
- **By name:** `npm run dev`, sign in as "ann", sign out, sign in as "ann" again: the same account.
- **With Discord:** in Docker, sign in. Discord's page asks for no e-mail address. Cancel once: the page says so. Sign out and in again.
- **Everywhere:** sign in in two browsers and press "Sign out everywhere" in one. The other goes to the sign-in page when its tab is opened again. Without that, you are still signed in the next day.
- **Supabase away:** stop the container `auth` and load the page: it says that the sign-in is not answering. Start it: you are signed in.
- **Needed:** Docker, two browsers, a Discord application. **Not tested:** the official site, which comes with child 33.
