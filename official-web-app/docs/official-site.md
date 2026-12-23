# The official site

For who runs https://leafpeek.app. Nobody else needs this page: to host a copy of your own, see the [README](../README.md).

Until the opening only the owner can open the site. Vercel asks everybody for a sign-in of its own first.

## What runs where

| Part | Where |
|---|---|
| Pages, and the reader's files | Vercel, in Portland |
| Players' accounts, and the database | Supabase, in Oregon |
| Building, and changing the database | this computer, by `npm run site -- deploy` |
| Settings and secrets | Vercel. A copy of the database's password is in `official-web-app/.env.site.local`, which Git ignores |

## Setting it up, once

Do these in order. **Never paste a secret into a chat, a file or a command.** Only step 5 asks for one, and it does not show it.

| | Where | What to do |
|---|---|---|
| 1 | Supabase | "Confirm email" seen on, then the e-mail provider off; Data API off; Site URL and Redirect URLs both `https://leafpeek.app/sign-in/end`; IP address forwarding on |
| 2 | Supabase > Database Settings > SSL Configuration | "Enforce SSL on incoming connections": on |
| 3 | this computer | `npm install -g vercel@latest`, then `vercel login` |
| 4 | Vercel > the project > Settings > General > Vercel Toolbar | Off, for Pre-Production and for Production |
| 5 | this computer, in `official-web-app/`, in a terminal window | `npm run site -- prepare`. It asks for two things, below |
| 6 | Supabase > SQL Editor | paste the text that step 5 printed, and press Run |
| 7 | this computer | `npm run site -- deploy` |
| 8 | https://leafpeek.app | sign in once |
| 9 | Supabase > Authentication > Sign In / Providers | "Allow new users to sign up": off, until the opening |

**What step 5 asks for**

- **The pooler's address:** Supabase > Connect > Transaction pooler. Copy it as it stands, with `[YOUR-PASSWORD]` in it.
- **A new secret key:** Supabase > Project Settings > API Keys. It begins with `sb_secret_`.

**What step 5 does by itself**

- It makes `.env.site.local`, and in it a password for `leafpeek_app`, the app's own user in the database.
- It hands `LEAFPEEK_DATABASE`, `SUPABASE_SECRET_KEY` and `LEAFPEEK_ADDRESS` to Vercel, for Production alone. The first two are stored as "Secret", so nobody can read them there again.
- It can be run again. Press Enter at the key to leave the one that Vercel has.

`SUPABASE_URL` and the sign-in in front of all addresses are set at Vercel already.

## Bringing a new version

`npm run site -- deploy`, with `main` checked out and no change that is in no commit. It takes these steps, and stops at the first that fails:

1. Look at the settings, at `vercel`, and at the commit.
2. Build from a fresh clone, and look for anything in the result that must not go up.
3. Send it up, without the domain.
4. Change the database, and look that Supabase's own web access reaches no table.
5. Ask the new version for its pages and for each of the reader's files. Then ask as a stranger, who must get nothing.
6. Move the domain to it.
7. Ask the same at https://leafpeek.app.

**Up to step 5 a failure leaves the site as it was.** After step 4 the database may already be changed. The last line of the output says how things stand.

**Ctrl+C** stops it at the end of the step. A second one stops it at once, and may leave a folder `leafpeek-site-…` among the temporary files.

## What its messages mean

| Message | What to do |
|---|---|
| `vercel` is missing, too old, or not signed in | step 3 of the setup |
| The database refused, with the code 28P01 | The password is wrong. **Do not simply try again:** after two wrong ones Supabase shuts this computer out for 30 minutes. Was the text of `prepare` run in the SQL Editor? |
| The database refused, with another code | [Postgres's list](https://www.postgresql.org/docs/17/errcodes-appendix.html) says what it means. A code such as `ENOTFOUND` or `ETIMEDOUT` means that there was no way to it |
| The result holds a settings file, or a program part | Nothing was sent. The build has changed; a developer has to look |
| `/health` answers 503 | The new version does not reach the database. Run `prepare` again, then `deploy` |
| `/news` does not name the new version | Vercel did not hand over the settings of the version |
| **A stranger gets an answer** | Look at once at Vercel > the project > Settings > Deployment Protection. "Vercel Authentication" must be on, for All Deployments |

## Another password or key

- **The database's password:** `npm run site -- prepare --new-password`, run the text that it prints in the SQL Editor, then `npm run site -- deploy`. Until that has ended, the site does not reach its database.
- **Supabase's key:** make a new one there, `npm run site -- prepare`, then `npm run site -- deploy`. Only then delete the old key.

## Limits of the free plans

- **Vercel:** 100 GB of traffic, 1 million requests and 4 hours of computing a month. Past one of them the site can be paused, and does not come back by itself.
- **Supabase:** 500 MB of data. After a week with little use it sends a mail, and about a week later it pauses the project until the owner presses "Resume project".
- **One version sent up** may have 100 MB. The command stops at 90.

## Not there yet

There are no backups, no command that goes back a version, and no overview. They come before the opening.
