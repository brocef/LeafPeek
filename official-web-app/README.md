# The official LeafPeek web app

This is LeafPeek's own site: a web app that players sign in to with Discord, to use LeafPeek in their browser with nothing installed.
Their browser reads the game itself, and no picture of it is sent to the site, unless the player adds one to a problem report. [docs/privacy.md](../docs/privacy.md) says what the site does keep.

**It is no part of the LeafPeek library**, and nothing in the library uses it.

- **To use it:** open the official site, https://leafpeek.app. It is being tried out, and not finished yet.
  The site is for people, by hand in a browser: no bots, no scripts, no scraping, and no interface for other programs (`/terms`). Programs may read `/terms`, `/privacy`, `/robots.txt` and `/llms.txt`, and nothing else. Whoever wants one runs a copy.
- **To host it, or to run it on your own computer:** you may do both; read on.
- **To build a tool of your own, use the library** and not this code: [docs/for-developers.md](../docs/for-developers.md) says how to begin, and
  [docs/displays.md](../docs/displays.md) how to show plugins in a web app of your own. This app can change at any time without a word to those
  who build on it.

A player can sign in and out, and sees LeafPeek's web interface with a profile page.

- **On the official site, and with `npm run dev`** (below, "For developers"), a player shares the game's window in Chrome or Edge, and sees on the site what LeafPeek reads. The browser reads the game itself:
  no picture of it is sent to the site, and nothing of what is read, but the details that a player sends along with a problem, one picture if they add it, and what a party gets. Settings, shop visits and sessions are kept in that browser, for each account. Removing the app or its database does not remove them; clearing the site's data in the browser does.
- **Up to 4 players of a party see how many of a party quest's items each of them holds,** on Party Quester's page and on the game. One makes the party and tells the others its code. They see the name that each one chose and the numbers, and nothing else.
- **LeafPeek's overlay can draw on the game what the page reads,** when it runs on the same computer. It is a small program of its own, `leafpeek-overlay`, and nobody has to have it. The one that LeafPeek gives out draws for https://leafpeek.app after a double click. For your own copy, start it with that copy's address: `leafpeek-overlay --page http://localhost:3000`. The page "Overlay on the game" says how.
- **With Docker no game can be shared yet:** the image does not hold LeafPeek's reader so far. The site says so in the place of the button.

**Do not open a copy in Docker to the internet yet.** It has no limit on requests: a stranger could fill its database, and make it ask Discord so often that
Discord refuses it. Use the domain `localhost`, on your own computer.

## Run it on your own computer

You need no knowledge of programming, but you will type commands into a terminal: "Terminal" on a Mac or on Linux, "Git Bash" on Windows, which
comes with git. (It was tried on a Mac.)

1. Install [Docker Desktop](https://docs.docker.com/get-started/get-docker/) and [git](https://git-scm.com/), and start Docker Desktop.
2. Get LeafPeek, and go into its folder. Every later command is typed there:

   ```sh
   git clone https://github.com/brocef/LeafPeek.git
   cd LeafPeek
   ```
3. Make an application of your own at Discord, which costs nothing:
   - Open [Discord's developer portal](https://discord.com/developers/applications), press "New Application" and give it any name.
   - Under "OAuth2", add this redirect, exactly as it stands here, and save: `https://localhost/auth/v1/callback`
   - The same page shows the "Client ID" and, after "Reset Secret", the "Client Secret". You need both in step 5.
4. Make the file for your own settings. This never replaces one that is there:

   ```sh
   (umask 077; cp -n official-web-app/settings/env.production.local official-web-app/.env.production.local)
   ```
5. Open it. Its name begins with a dot, so Finder and other windows may not show it; use the command for your computer:
   - Mac: `open -e official-web-app/.env.production.local`
   - Windows: `notepad official-web-app/.env.production.local`
   - Linux: `nano official-web-app/.env.production.local`

   Fill in what is empty behind the `=` signs, and save:
   - `LEAFPEEK_SECRET` and `LEAFPEEK_DATABASE_PASSWORD`: run `openssl rand -hex 32` twice, and use one line for each.
   - `DISCORD_CLIENT_ID` and `DISCORD_CLIENT_SECRET`: from step 3.

   Show this file to nobody. Git ignores it. Do not write into `.env.production`, which comes with LeafPeek and is the same for everybody.
6. Start the app. The first time takes some minutes. The command ends when everything runs:

   ```sh
   docker compose -f official-web-app/compose.yaml up -d --build --wait
   ```
7. **If it says that a container is unhealthy, or ends with an error**, ask the app why. The last lines say which setting is wrong and what to do:

   ```sh
   docker compose -f official-web-app/compose.yaml logs settings server
   ```

   Put it right in `.env.production.local`, and do step 6 again. Three errors have another cause:
   - "port is already allocated" or "ports are not available": another program on your computer uses port 80 or 443. End that one, and do step 6 again.
   - "Pool overlaps with other one on this address space": another program uses the addresses that the app wants for itself. In
     `.env.production.local`, take away the `#` before `LEAFPEEK_NETWORK=10.213.77`, and do step 6 again. If a second copy of this app runs, stop that one instead.
   - "There is no room on the disk for the reader's files": make room on the disk where Docker keeps its data, and do step 6 again. After an update that stopped with this,
     go back first, as "Go back to the version before" says.
8. Open `https://localhost/` and sign in. Your browser warns once that it does not know the certificate, because the app made it itself. On your own
   computer you can go on: in Chrome, "Advanced" and then "Proceed to localhost".

**Afterwards**

- It starts again with Docker by itself. To stop it: `docker compose -f official-web-app/compose.yaml stop`. To start it, or after a change in
  `.env.production.local`: step 6.
- To remove it, with the accounts it holds: `docker compose -f official-web-app/compose.yaml down --volumes`. Then nothing can bring them back.

## Host it for others

**Not on the open internet before the app limits requests**; see the warning at the top. The steps are here so that you can prepare. They are those above,
with these differences:

- **A computer** that is always on, with Docker installed the usual way: "rootless" Docker cannot open ports 80 and 443. The app is made for few players.
- **A domain** that points to that computer, and its ports 80 and 443 open to the internet. No other port needs to be open.
- **In step 3**, the redirect is `https://<your domain>/auth/v1/callback`.
- **In step 5**, take away the `#` before `LEAFPEEK_DOMAIN` as well, and write your domain there, in small letters and nothing else.
- **In step 8**, open `https://<your domain>/`. The app gets a real certificate by itself, from Let's Encrypt or ZeroSSL, and renews it. That can take a minute
  the first time. If the browser still warns after that, `docker compose -f official-web-app/compose.yaml logs proxy` says what is wrong; most often the
  domain does not point to the computer yet, or port 80 or 443 is closed.

You are then the one who keeps players' Discord ids, names and the addresses of their pictures. They are in the database, also of players who signed in once, and in the backups. E-mail addresses are not asked for.
What players report and suggest is there too. `docker compose -f official-web-app/compose.yaml exec database psql -U postgres -d leafpeek -c "select created_at, kind, words, details from feedback order by created_at"` shows it. It is strangers' text.
Keep the computer and the backups safe, and take new versions soon.

The page `/privacy` tells players what the app keeps. Write into `LEAFPEEK_CONTACT` in `.env.production.local` whom they may ask about it: an e-mail address, or the address of a page, or two with a comma between them. Everybody can read it there.

The page `/terms` says that whoever runs a copy sets the rules for using it, and names the same contact. The rules of the official site do not hold for your copy. To show your own, change `Copy` in `app/terms/page.tsx`.
The official site's word to crawlers and AI agents is not on a copy: nothing of it stands on its pages, and `/robots.txt` and `/llms.txt` answer 404.

## Learn of a new version

The app never asks by itself whether there is a newer one.

- On [LeafPeek's GitHub page](https://github.com/brocef/LeafPeek), choose **Watch**, then **Custom**, then **Releases**. GitHub then sends you an e-mail for each
  release.
- Without a GitHub account, follow `https://github.com/brocef/LeafPeek/releases.atom` in any feed reader.
- A release that fixes a security fault of this app has a title that begins with "Security:". Take it at once.
- `git describe --tags`, in LeafPeek's folder, says which version you have now.

## Take a new version

In a terminal, in LeafPeek's folder, change the first line to the new version, and paste the whole block:

```sh
NEW=v1.2.0
! git show-ref -q --verify "refs/heads/$NEW" &&
BACKUP=~/leafpeek-backups/$(date +%Y-%m-%d-%H%M%S)_$(git describe --tags --always).sql &&
mkdir -p ~/leafpeek-backups && chmod 700 ~/leafpeek-backups &&
docker compose -f official-web-app/compose.yaml exec -T database pg_dump -U postgres leafpeek > "$BACKUP.unfinished" &&
mv "$BACKUP.unfinished" "$BACKUP" &&
echo "The backup is $BACKUP" &&
git fetch --tags &&
git checkout -q "$NEW" &&
docker compose -f official-web-app/compose.yaml pull --ignore-buildable &&
docker compose -f official-web-app/compose.yaml build --pull &&
docker compose -f official-web-app/compose.yaml up -d --wait &&
echo "DONE: the server is now $NEW" ||
echo "STOPPED: if a line above says 'The backup is', go back with the next block. If none does, nothing was changed."
```

- The first line takes a version, such as `v1.2.0`. A branch, such as `main`, is refused: your computer's copy of it may be old.
- The last line says how it ended. After a failure nothing more is run.
- Players stay signed in, and open pages go on. When something that players see has changed, those pages say within 5 minutes that a new version is ready, and players reload when it suits them.
- The app keeps the files of LeafPeek's reader for two versions, for pages that are still open. The disk needs room for a third during an update. So far the image holds no such files.
- The backups hold Discord ids and names. Keep them as safe as the app itself, and delete them after 30 days.
- **Once a month, run the block even with no new version**, with the version you have now. It brings fixes to the systems that the app runs on.

## Go back to the version before

Change the first line to the file that the update named, and paste the whole block:

```sh
BACKUP=~/leafpeek-backups/2026-12-22-140812_v1.1.0.sql
grep -q "PostgreSQL database dump complete" "$BACKUP" &&
OLD=$(basename "$BACKUP" .sql) &&
git checkout -q "${OLD#*_}" &&
docker compose -f official-web-app/compose.yaml build &&
docker compose -f official-web-app/compose.yaml stop server auth &&
docker compose -f official-web-app/compose.yaml up -d --wait database &&
{ cat "$BACKUP" && echo "create table public.all_arrived ();"; } | docker compose -f official-web-app/compose.yaml exec -T database psql -U postgres -d leafpeek -q -1 -v ON_ERROR_STOP=1 -c "drop schema public, auth cascade; create schema public" -f - -c "drop table public.all_arrived" -c "delete from auth.sessions" &&
docker compose -f official-web-app/compose.yaml up -d --wait &&
echo "DONE: the server is ${OLD#*_} again" ||
echo "STOPPED: nothing after the failed line was run. Check the file's name in the first line and paste the block again."
```

- It is for an update that stopped, and for one that worked and is not wanted. **What was stored after the backup is lost**, and an account that was deleted
  after it is there again.
- Everybody has to sign in again.
- After an update that stopped, go back first, and only then try again.
- **If going back stops too**, the app may stand still, but its data are as they were. Try an older backup, or start the version that you had before you
  pasted the block: `git checkout v1.2.0`, with that version's name, and then step 6.

## For developers

You need git, Node 24.12 or a later 24, Docker, which must run, Rust with a Clang that can make WebAssembly ([what the reader needs](../docs/browser-reader.md#making-the-files)), and Chrome or Edge.

1. In LeafPeek's folder, install the library's own packages, and then the app's, which hold a copy of the library:

   ```sh
   npm ci --ignore-scripts
   cd official-web-app
   npm run library
   ```
2. Open `.env.development.local`, which step 1 made, and write `yes` behind `LEAFPEEK_NAME_SIGN_IN=`. The others can stay empty.
   **Never forward this port or put a tunnel in front of it:** strangers could then sign in as anybody.
3. Run `npm run dev`, and open `http://localhost:3000` in Chrome or Edge. It starts a database and Supabase's sign-in program in Docker, which only your own computer reaches, and stops both when you
   end it. You need no account at Supabase. Each start makes the files of LeafPeek's reader. The first one compiles it, which takes some minutes.
   Without Rust the app starts all the same, and the terminal says what is missing; no game can be shared then.
   This is **development mode**: LeafPeek has a panel more, whose Report and Capture save pictures of the game on your computer, for work on LeafPeek itself
   ([LeafPeek's guide](../CONTRIBUTING.md#development-mode-and-collection-tasks)). The terminal says into which folder. To try what players get, run `npm run dev -- --plain`.
4. Type any name and press "Sign in with this name". The same name is the same account each time.
5. Press "Share the game", and choose the game's window. The page shows what LeafPeek sees in it. When that is right, press "Start".

**Signing in with a name alone is only for this.** There is no password, so whoever reaches the app can sign in as anybody. It works only with
`npm run dev`, which only your own computer can reach as long as you forward no port. Everything else refuses to start with the setting, and says why. Docker does
not read `.env.development.local`, so you can leave the setting there.

**To try the sign-in with Discord as well,** make an application there as step 3 of "Run it on your own computer" says, with the redirect
`http://localhost:9999/callback`, and fill in both Discord settings. The page then shows both ways.

What you store stays until you remove it: `docker compose -f compose.dev.yaml down --volumes`, in `official-web-app`.

If a setting is missing or wrong, the app does not start, and says which one and what to do. `npm run settings` makes the settings files again when they
are missing; it never touches one that is there.

## More

- [.env.example](.env.example): every setting, what it is for and where it belongs. A list to read, and not a file to copy.
- [docs/design.md](docs/design.md): how the app is built, and why.
- [docs/official-site.md](docs/official-site.md): only for who runs the official site: setting it up at Vercel and Supabase, and bringing a new version.
- [docs/development.md](docs/development.md): its commands and tests, and how it takes the library.
