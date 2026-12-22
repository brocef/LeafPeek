# Spec: sign in with a typed name, for local development only

"Part 2" is the item `2026-12-20-server-part-2-the-server-s-skeleton`. Paths are inside `official-web-app/`.

## Capability changes

- **Changed:** `official-web-app/sign-in`. A developer who runs the app with `npm run dev` can sign in by typing a name.
- **Taxonomy, changed:** `account`. In local development an account can also be known by a typed name.

## Problem

Nobody can sign in without an application of their own at Discord: `shared/settings.ts` refuses to start without both Discord settings, and
`shared/sign-in.ts` knows no other way. That is much to ask of somebody who only wants to try the app or work on it.

## Goals

- Type a name, press a button, be signed in. The same name is the same account.
- Off by default. **It can never be on for a real site.**

## Non-goals

- Not in Docker, also not on one's own computer. The owner said "only on in local dev mode".
- No password, no list of names, no way to turn a name account into a Discord account.
- Nothing here protects against other programs or other people who use the same computer.

## Design

### 1. The setting

`LEAFPEEK_NAME_SIGN_IN=yes`. Missing or empty is off. Any other value stops the start: "no" or "true" is never guessed at.

### 2. What must be true when it is on

Else every program ends at its start with code 2 and a sentence that says why:

- it was started by `npm run dev` (section 3);
- it does not run in production mode;
- `LEAFPEEK_ADDRESS` begins with `http://localhost`;
- `LEAFPEEK_DATABASE` is on `localhost`. This is more than was asked: it keeps typed names out of a real site's database;
- the session program was told to listen on `localhost`.

### 3. How a program knows that `npm run dev` started it

- **`scripts/dev.ts` is asked while it runs.** It listens on a free port of 127.0.0.1 and answers with a random text of this one run. It gives port
  and text to its programs in `LEAFPEEK_DEVELOPMENT_RUN`, and each asks once at its start.
- **A value written into `.env` does not help.** The run it names is over, so nothing answers. `dev.ts` also writes over it.
- **Beside it, Next.js's build.** `next build` writes "production" into the code itself, so a built app refuses whatever its environment says.

**What would fool it:** somebody who copies the value out of a run that is going on into another program on the same computer, or who changes the code.

### 4. Only this computer

- `dev.ts` starts both programs on `localhost`, as before.
- With the setting on, Next.js also ends every connection that does not come from this computer, however it was started.
- **Never forward this port or put a tunnel in front of it.** What is forwarded comes from this computer, and whoever asks without a browser writes any `Origin`.
  So a plain forward of the port, and a proxy that writes `Host` anew, let strangers sign in as anybody.
- Requests with a header that tunnels and proxies add (`X-Forwarded-*`, `Forwarded`, `X-Real-IP`, `Via`) get the answer for an unknown page. A stranger cannot take such a header
  away, so this surely refuses each proxy that adds one.
- Nothing cheap refuses the rest. A plain forward adds nothing to see, and a text of this run in the page's form could be read by a stranger with the page.

### 5. Another web site in the same browser

| Attack | What stops it |
|---|---|
| A page posts the form, to sign the person in as a name of its choice | `Origin` must be the app's own, character for character; missing and `null` are refused with 403 |
| The same with a GET, a picture or a link | the route only knows POST |
| JSON, plain text or a file form | anything but an ordinary form is refused with 415, and a body over 1,000 bytes or of no stated length with 413 |
| A site whose name is made to lead to 127.0.0.1 (DNS rebinding) | `Host` must be the app's own, for every request; else the answer is that for an unknown page |
| Reading a page or a WebSocket | no answer allows another site to read it; both WebSockets, that of the app and that of Next.js's development tools, need the app's `Origin` |
| Using the session's cookie | it is `SameSite=Lax`, `HttpOnly` and `__Host-`. Another program at `localhost:<other port>` counts as the same site and gets it sent along, so `Origin` decides |

### 6. When it is off

- **The route is not there.** Its file is `route.dev.ts`, an ending that Next.js takes for a route only when `next.config.mjs` names it: in development, with
  the setting on. So a build never holds it.
- **No page mentions it**, also not `/sign-in?problem=name`, and no script does. A test looks at the build and at the pages.

### 7. Docker

- `compose.yaml` does not give the setting to any container. Alone, that would ignore it without a word.
- So Compose itself stops when `.env` holds it, before it starts a container, and says to remove it.
- Whoever adds it to `compose.yaml` meets the settings check, which refuses it.

### 8. Accounts

- **A Discord account** has a row in `discord_identities`, and the made-up e-mail address `<17 to 20 digits>@discord.invalid`.
- **A name account** has no such row, and the address `name.<name>@discord.invalid`. The table demands this ending of every address.
- The two forms never meet: one begins with a digit, the other with a letter. The library finds a Discord player by the row, then by that address, and
  finds a name account by neither.
- **No migration is needed**, so a real site's database knows nothing of this.
- **With the setting off, a session counts only when its account's address is that of a Discord account.** Any other kind does not count.

### 9. Names

- 1 to 20 of the letters a to z, digits, `-` and `_`. Spaces around it are dropped, and capitals become small letters: "Alex" is "alex".
- Anything else is refused with a sentence. No other alphabet is let in, so no two names look alike.
- No log holds a name, Postgres's own included: a new account is made in a way that raises no error when it is there already.

### 10. How a session is made

- By Better Auth, through a plugin of our own in `shared/sign-in.ts`, with one function that has no address (`createAuthEndpoint.serverOnly`).
- So the cookies, the 7 and 90 days, the check of accounts being deleted and signing out are those of part 2.
- **None of its ready plugins is used.** `anonymous` makes a new account each time, adds a route that deletes accounts, and needs a column; `username` needs a password,
  and adds a route that says which names exist.

### 11. Discord beside it

- With the setting on, both Discord settings may be missing. One alone is still an error.
- With both, the page shows both ways to sign in. With none, only the name.

### 12. The page

It says: "Only for local use, on your own computer. There is no password: whoever can open this page can sign in with any name."

## Acceptance criteria

1. `npm run dev` with the setting and no Discord settings: a browser signs in by a name, sees it, has a WebSocket, and signs out.
2. "Alex" and " alex " are one account; "bob" is another. Names that break section 9 are refused with the sentence and make no account.
3. With the setting and any one of section 2's conditions not met, the program concerned ends with code 2 and names the setting: the settings check,
   the migration step, the container's start, `next start`, `next dev` by hand, and the session program.
4. A made-up or old `LEAFPEEK_DEVELOPMENT_RUN` is refused.
5. From the computer's outside address, no port answers.
6. Each row of section 5 has a test.
7. Off: `/sign-in/name` answers as `/no-such-page` does, for GET and POST; the build's list of routes and its files for the browser do not name it; the page of
   `?problem=name` is the one of any unknown problem.
8. `docker compose config` stops with a sentence when `.env` holds the setting, and names it for no container when it does not.
9. In one database, a name of digits equal to a Discord id and the Discord player with this id get two accounts, in either order.
10. A session of a name account gives 401 and no page once the setting is off, in both programs.
11. No output of either program holds a name.
12. Without Discord settings the start is refused as before when the setting is off.

## Risks

- **A forward of the port, or a proxy that writes `Host` anew and adds no header of its own,** lets strangers in (section 4). The README, `.env.example` and the settings file say never
  to do it.
- **A name in a request that the browser shows** is no secret: the page itself shows it.
- A later version of Next.js could treat file endings in another way. Criteria 1 and 7 would fail.

## Read as an attacker

- **A colleague puts the setting into a real server's `.env`.** With Docker, Compose stops. Started by hand, the programs stop: nobody answers for the run, and the build is a
  production one. With `npm run dev` on that server, it listens on localhost alone, and a proxy in front that
  leaves `Host` as it is, or adds a header of its own, is refused. One that does neither lets strangers sign in as anybody.
- **A stranger in the same Wi-Fi** finds no open port.
- **A hostile page in another tab** fails at `Origin`; with DNS rebinding, at `Host`.

## QA plan

For the project owner. Needs Node, Postgres and Chrome, and no Discord account.

1. **Sign in by name** (new). Follow the README's "Without Docker, for developers". Expected: the page says it is for local use; type a name, and the next page says "Signed in as"
   and the name. Sign out, type it in capitals: the same name shows.
2. **The setting in Docker** (new). Leave it in `.env` and start the app with Docker. Expected: it does not start, and says to remove the setting.
3. **Unchanged.** Without the setting, the sign-in page has only the Discord button.

Not tested by hand: requests from other sites and other computers, logs, one database used both ways (automated).

## Added 2026-12-22: the settings files

The owner decided it while this was built: settings follow the usual pattern. It holds wherever this spec says `.env`.

- `.env.<environment>` is tracked and holds no secret; `.env.<environment>.local` is ignored and holds this computer's own values. `development` is `npm run dev`, `production` is Docker.
- The setting for names belongs in `.env.development.local`. Docker does not read that file, so the QA plan's second scenario now is: write
  `LEAFPEEK_NAME_SIGN_IN=yes` into `.env.production.local` and start with Docker. Expected: it does not start, and says to remove the setting.
- A new clone gets the local files from `npm run library`, `npm run dev` or the README's `cp -n`, with every setting empty and readable by their owner alone. A file that is there is never opened.
- An empty setting counts as missing, and hides no value of the tracked file or the environment.

**Criteria**

13. The tracked files hold only the settings that a test lists, and no secret. No local file is tracked, and Git ignores each.
14. Making the files leaves a filled, an empty and a closed file as they are.
15. `npm run dev`: environment, then local file, then tracked file; empty ones skipped; both programs and the migration have the same values.
16. Docker: a missing file or an empty secret makes no container and is named; the README's commands need no option.
17. A leftover `.env` stops `npm run dev` with a sentence that says where its content belongs.

18. `.env.example` stays, by a later decision of the owner the same day, as a list to read: every setting that the app's code, Compose's files or the scripts read, and no other. Those that
    programs give each other stand in a part of their own. A test fails when a setting is forgotten there.

**Added after the security review**

19. With the setting on, a request with a header of a tunnel or proxy gets the answer for an unknown page and makes nothing, also with the right `Host` and `Origin`.
20. In Docker, a secret or one of Discord's two values that stands in a plain `.env` or in the environment makes no container and is named. Compose cannot tell the two apart, so these
    four no longer come from the environment there.

How it is built, and why Compose gets its files through `include`, is in `official-web-app/docs/design.md`, "Settings files".
