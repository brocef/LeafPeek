## What and why
The owner, 2026-12-22: "We can also make a local-only auth method that simply requires someone to type in a username (no password). Would be flagged off by default and only on in local dev mode." With it, nobody needs a Discord application to try the web app on their own computer or to work on it.

## Wanted
- The sign-in page has a field for a name and a button. The same name is the same account each time; a new name makes one. No password.
- **Off by default,** and on only when a setting asks for it **and** the app runs in local development mode.

## Constraints
Anyone who can reach such an app can sign in as anyone, so it must not be possible to switch it on for a real site by mistake:
- With the setting on and anything else not local (the app's address is not `localhost`, or production mode), the programs refuse to start and say why, in place of ignoring the setting.
- With it on, both programs listen on this computer alone.
- While it is off, its route does not exist, and no page mentions it.
- The page says plainly that this sign-in is for local use.
- Accounts made this way can never be taken for a Discord account, also when the same database is used later with Discord.
- With it on, the Discord settings are not needed.

## To settle in the spec
Whether the ready-made container on one's own computer counts as local development mode. The owner said "only on in local dev mode", so the first answer is no: `npm run dev` alone.

## References
Part 2 (sign-in, settings, `scripts/dev.ts`), part 10 (the guide's section on running it locally).
