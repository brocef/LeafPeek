QA plan

For the project owner. Nobody else can open the site before the opening.

**Needed:** the steps 1 to 16 of the spec's section 11, a computer with Chrome or Edge, the owner's accounts at Vercel and Discord, and a second browser (or a private window) that is signed in nowhere.

## Stop 1: the site for the owner alone

1. **Open https://leafpeek.app.** Expected: Vercel asks once for the owner's sign-in there. Then LeafPeek's sign-in page shows.
2. **Sign in with Discord.** Expected: Discord asks for the name and picture only, not for the e-mail address. The Overview shows, with the owner's name at the foot of the side bar.
3. **Reload the page, close the browser, and open it again.** Expected: still signed in.
4. **If sharing the game is built by then:** press "Share the game" and choose the game's window. Expected: LeafPeek loads (about 23 MB the first time) and shows level and map. The second time it loads much faster.
5. **Sign out on the profile.** Expected: the sign-in page.
6. **Open https://leafpeek.app in the second browser.** Expected: Vercel's own sign-in page, and nothing of LeafPeek.
7. **Then switch off "Allow new users to sign up" at Supabase** (step 17), and sign in once more. Expected: it works, since the account exists.

## Stop 2: before players come

1. **A new version while a page is open.** The orchestrator brings one. Expected: the open page says that there is a new version, and goes on. After a reload it is the new one.
2. **Going back.** `npm run site -- back`. Expected: the version before is there again, and the owner is still signed in.
3. **A backup, and the overview.** `npm run site -- backup`, then `npm run site -- overview`. Expected: a file in the backups' folder; the overview says "today" for the last backup, and how full the database is.

## Not tested by the owner

- Putting a backup back, a full database, and Supabase's closed doors: the tests and the command do that, against databases of their own.
- Load on the real site: Vercel's rules forbid load tests.
- Safari and Firefox, in which no game can be shared.

## What must not have changed

The app in Docker and with `npm run dev`: the same start, the same pages, the same settings files.
