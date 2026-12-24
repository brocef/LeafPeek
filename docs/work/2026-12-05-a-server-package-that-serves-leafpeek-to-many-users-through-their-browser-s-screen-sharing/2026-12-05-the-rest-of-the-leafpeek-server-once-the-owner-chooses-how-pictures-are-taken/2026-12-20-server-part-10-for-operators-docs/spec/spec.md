# Spec: the privacy notice, and the licences of what the site gives out

Written on 2026-12-23, the day on which https://leafpeek.app opened to everybody. "The parent" is `../../spec/spec.md`; "deleting" is the item `../2026-12-20-server-part-8-kept-between-visits/`; "saving" is `../2026-12-22-plugins-data-saved-in-the-browser-one/`.
Paths are in `official-web-app/` unless they say otherwise. **Tried** means: tried for this spec against the tests' own sign-in program (2.200.0) and a made-up Discord. Nobody opened the real site's data for it.

**Where part 2, the licences, was built otherwise than this spec says** (2026-12-23; the code holds)

| This spec | Built |
|---|---|
| FFmpeg's text is in OpenCV's package (section 6) | That copy lacks the end of the LGPL's text. The whole one, from FFmpeg's source at 4.4.1, is in `tools/reader-licences/` |
| SQLite and liblzma need no text (section 6) | Neither do the game's names and pictures: no licence covers them, and `licences.txt` says so |
| The page's fixed text names FFmpeg, OSMS Data Explorer and Nexon (section 6) | Also the sentence that libjpeg's licence asks for: "This software is based in part on the work of the Independent JPEG Group" |
| The pages' scripts hold React and Next.js (section 6) | Also SWC's helpers, process, core-js 3.38.1, whatwg-fetch 3.0.0, object-assign 4.1.1 and GitHub's mark. The page shows the text of each |
| `tools/build_reader.py` stops when a part has no text | Also when a text in the folder is for another version than the list names |

**This is not legal advice.** Section 7 names what the owner decides.

## Capability changes

| | Capability | What it says |
|---|---|---|
| new | `official-web-app/privacy-notice` | Without signing in, I read in plain words what the site keeps about me, why, where, for how long, who sees it, and how I delete it. |
| new | `official-web-app/licences` | I see which programs by others the site gives out, under which licences, and where their source is. |

## Problem

- **The site is open and says nothing about what it keeps.** `/privacy` answers 404 (asked on 2026-12-23).
- **Nobody can ask what is kept,** since the site names no address for it.
- **It gives out programs of others without their licences on any page.** One of them, FFmpeg, asks for a visible notice.

## Goals

1. One page, `/privacy`, true for the code that is online with it.
2. It opens without a sign-in, and while Supabase is away.
3. A change that keeps something new fails a test until somebody has looked at the notice.
4. A page `/licences` for what a player's browser gets.

## Non-goals

| Left out | Where it goes |
|---|---|
| **The guide for operators** (hosting for others, backups, their duties) | An item of its own, later. With it go the capability `self-host`, the term `operator` and the key that names data in browsers, which no longer exists |
| The buttons that delete | "Deleting". **Both go online together:** the notice names the button. The owner on 2026-12-23: "Just add a delete button. Easier than fielding emails." |
| A question about cookies when the page opens | None: the only cookies are those of the sign-in, set when the player presses the button |
| Other languages; an archive of earlier notices | None. Git holds the earlier ones |

## Design

### 1. What is kept today

**At Supabase, about an account** *(tried: `test/database/kept.test.ts` holds the list of every column that is filled after two sign-ins and a renewal; names of tables are in the schema `auth`)*

| Table | What it holds of a player |
|---|---|
| `users` | our id for the account; made, changed, last signed in; in `raw_user_meta_data`: Discord id, username, display name, the picture's address |
| `identities` | the same four from Discord, once more, with times |
| `sessions` | one for each signed-in browser: made, renewed, and the internet address. [Each renewal overwrites the address](https://github.com/supabase/auth/blob/v2.200.0/internal/tokens/service.go), about once an hour of use. The browser's kind is only `node`, since our server asks. **Signing out deletes the row. It stays when a player only deletes the cookies, or signs out while Supabase is away;** nothing cleans it up, and "Sign out everywhere" does |
| `mfa_amr_claims` | for each session: that it began at Discord, and when. It goes with the session |
| `refresh_tokens` | the keys with which a sign-in is renewed |
| `flow_state` | only of a sign-in that was broken off after Discord: the account's id, and both passes of Discord (`identify` alone). Supabase's program removes it at some later request, [once it is 24 hours old](https://github.com/supabase/auth/blob/v2.200.0/internal/models/cleanup.go). Each request cleans one of several tables, so on a quiet site it can take longer |
| `audit_log_entries` | nothing new: switched off on the official site since 2026-12-23, and in development. **Before the notice goes online** the old rows are emptied (`spec/qa-plan.md`, step 7): the owner on 2026-12-23 saw a few there, of the first accounts |

No e-mail address, phone number or password is in any of them. **Our own tables hold no player** (`database/migrations/`: only `migrations`).

**In logs**

| Where | What | How long |
|---|---|---|
| Vercel, [runtime logs](https://vercel.com/docs/logs/runtime#limits) | time, path, browser's kind; our own lines, which name nobody (`shared/log.ts`) | 1 hour on the free plan |
| Vercel, [observability](https://vercel.com/docs/observability) and [firewall](https://vercel.com/docs/vercel-firewall/firewall-observability) | requests, the latter also by internet address, with the country and the internet provider | 12 hours for the first. The second goes back [24 hours](https://vercel.com/docs/cli/firewall) on every plan; whether the free one keeps more is not said |
| Supabase, [logs](https://supabase.com/docs/guides/observability/logs) | requests with address and kind of browser; for each sign-in, sign-out, renewal and deletion the account's id and, as `actor_name`, the Discord username. That goes on although the audit log in the database is off ([source](https://github.com/supabase/auth/blob/v2.200.0/internal/models/audit_log_entry.go)) | 1 day on the free plan |
| Both, by an open page | it asks `/news` every 5 minutes, and each time Supabase is asked who is signed in. So both see when LeafPeek was open, and Supabase's [gateway log](https://supabase.com/docs/guides/observability/logs) can name the account each time | as above |
| Both companies, for themselves | [Vercel](https://vercel.com/legal/privacy-policy) names visitors' addresses and the place derived from them | Vercel names no time, only "the minimum necessary period". Supabase's own notice says that it does not cover the players of its customers, so ours does not send them there |

**Backups:** none. Supabase's free plan [has none](https://supabase.com/pricing), and we make none yet (`docs/official-site.md`, "Not there yet").

**In the browser**

| What | Holds | Until |
|---|---|---|
| Cookies `__Host-leafpeek…` | our passes, and what `users` holds. Discord's own passes are taken out before the cookie is written | signing out, or 400 days after they were last set (`@supabase/ssr`) |
| With "saving": the database `leafpeek:<part>` (IndexedDB) and the mark `leafpeek-kept-<part>` (`localStorage`) | settings, shop visits with sellers' names, sessions; the mark holds nothing | somebody deletes them |

### 2. The page

- **`/privacy`, drawn by the server, with nothing asked of Supabase or the database.** It does not look at who is signed in, and `proxy.ts` renews no sign-in for it (`NOT_RENEWED`). So it opens at once while Supabase is away, and sets no cookie.
- **The text is `app/privacy/Notice.tsx`,** and `notice.md` beside this spec holds only what changes later. It has one card of its own width, headings and tables, no script.
- **Linked** from the foot of every card outside the interface (`app/Gate.tsx`: signing in, the site being away, an unknown page) and from the profile. In a tab of its own from the profile, so that reading the game goes on.
- **On the sign-in page that link is a sentence:** "What we keep about you stands in our privacy notice." It is there before anything is sent to Discord.

### 3. Whom to write to

- **A new setting, `LEAFPEEK_CONTACT`:** an e-mail address or an `https://` address. It stands at Vercel and in the owner's `.env.site.local`, and never in the repository, which is public. Another person's copy names its own.
- **`npm run site -- prepare` asks for it, and `deploy` stops without it,** so that the official site never says "ask whoever runs this".
- **The account number in the profile,** for a player who asks what is kept about them, or whether a deletion went through. Discord names are public, so a name proves nothing. The account's id is known to the player alone, and the page has it already (`Profile.tsx`). So the profile shows it as "Account number".
- **What the owner then does** stands in `docs/official-site.md`: Supabase > Authentication > Users, look for the number.

### 4. Two texts

- **The official one** when the app's own address is `https://leafpeek.app` (`SITE` in `shared/settings.ts`). A stranger's copy at Vercel gets the other one.
- **A short one on every other copy,** since it runs elsewhere, with other logs and backups that we do not know. It says so, and whom to ask.

### 5. How it stays true

| Guard | What it does |
|---|---|
| **A test over the browser's storage** | Names every file of the app and the library's build that uses cookies, `localStorage`, `sessionStorage`, IndexedDB or the browser's cache. A new one fails, with the sentence "Look at `/privacy` first" |
| **A test over the tables** | After two sign-ins, the columns in `auth` that hold something are exactly those of section 1, and `public` has only the tables that the notice knows. A newer version of the sign-in program that keeps more fails it |
| **`docs/official-site.md`** | "Before you change a plan or a switch at Vercel or Supabase, look at `/privacy`": Supabase's $25 plan keeps logs for 7 days and backups for 7, Vercel's paid plan can keep logs for 30, and Bot Protection at "Challenge" shows visitors a page of Vercel's with a script of its own |
| **`npm run site -- deploy`** | asks the new version for `/privacy`, and stops when it names nobody to write to |

**Not covered:** Supabase can run another version on the official site than our tests do.

**Whoever is merged second makes the text fit.** If "saving" comes after the notice, the first test fails in its branch and names the passage. Later the same holds for settings and history with the account (children 11, 29), limits (12), backups, and players' reports (`2026-12-23-players-can-report-a-leafpeek-malfunction-in-a-few-easy-steps`).

### 6. Licences

**What must be shown, and what is there** *(looked at: the four downloads, and the scripts of https://leafpeek.app on 2026-12-23)*

| Given out | What it asks | There today |
|---|---|---|
| FFmpeg, inside OpenCV (LGPL 2.1) | a visible notice that it is used; the text; the exact source; how to build it again | **Notice: no.** The text is inside OpenCV's package. Source and recipes are in `packages.json`, which goes out with the reader but is linked nowhere |
| OpenCV (Apache 2.0), its Python package (MIT), NumPy (BSD and others), PyYAML (MIT) | their texts | inside each package that is given out |
| Pyodide, hiwire (MPL 2.0) | where the source is | in `packages.json`, linked nowhere |
| Python, and what is compiled into it and Pyodide; LibYAML, libjpeg and others in the packages | their texts | **not all:** Pyodide's download holds none |
| React and Next.js, in the pages' scripts (MIT) | copyright and text | **no:** the build has taken them out |
| Item and map data of OSMS Data Explorer (CC BY 4.0) | name, licence, link | in `packages.json`, on no page |
| Names from the game | nothing gives us a licence; it is fair to say that they are Nexon's, and that LeafPeek is not Nexon's | on no page |
| **Fonts** | nothing: the site gives out none, and takes those of the player's system (`leafpeek/look/look.json`) | – |

**The page `/licences`**

- **First, as text of the page:** that LeafPeek uses FFmpeg under the LGPL 2.1, with links to its source and recipes; the credit to OSMS Data Explorer; Nexon's names.
- **Then the reader's parts,** taken by the page from `/reader/<version>/packages.json`, so that the list is always that of the files given out: name, version, licence, source.
- **The texts** go out with the reader in one file, `licences.txt`. `tools/build_reader.py` puts it together from the packages and from a new folder, `tools/reader-licences/`, and stops when a part of the list has no text. SQLite and liblzma are in the public domain and need none.
- **React's and Next.js's texts** stand on the page itself. A test compares them with the installed packages.
- **Linked** from `/privacy` and the profile. A copy without the reader shows the page without the list.

### 7. What the owner decides

| Question | Recommendation |
|---|---|
| **Which address for questions?** | **Both `privacy@` and `support@`,** the owner said later the same day: the setting takes two. **Decided by the owner on 2026-12-23:** `privacy@` at the site's own domain, forwarded to where the owner reads. The owner has set the forwarding up, and a test message arrived the same day. Not GitHub's issues: they are public, and a player would have to write there who they are |
| **Does the notice name a person?** | The text says "whoever runs LeafPeek". Laws in Europe ask for the name and address of who is responsible. As long as only friends try the site, leave it so; before it is announced, ask somebody who knows, and about a minimum age too |
| **Deleting by hand, within a week?** | **Decided by the owner on 2026-12-23:** "Just add a delete button. Easier than fielding emails." |
| **What of a player who can no longer sign in,** say because Discord closed their account? | **Decided by the owner on 2026-12-23:** nothing is built for it now; they write to the address for questions. "This is an edge case that doesn't deserve our attention right now." |
| **How long are messages to that address kept?** | **Decided by the owner on 2026-12-23:** the notice says that they are kept, and promises no end. |

## Acceptance criteria

1. `/privacy` and `/licences` answer 200 without a cookie, with one, and while Supabase refuses every connection; in the last case within 2 seconds. None of these answers sets a cookie, and Supabase gets no question for them.
2. With the address `https://leafpeek.app` `/privacy` shows the official text with all its parts. With any other address it shows the short one, which names neither company, no place and no time for logs.
3. `LEAFPEEK_CONTACT` stands on the page as a link. A value that is neither kind of address stops the start with a sentence. `deploy` stops before it builds when Vercel does not have the setting.
4. The sign-in page, the page for an unknown address and the profile link to `/privacy`. From the profile it opens in another tab, and a share goes on.
5. The profile shows the account's id as "Account number".
6. A new use of the browser's storage, a new table in `public`, and a further filled column in `auth` each fail a test that names `/privacy`.
7. `/licences` names every part of `packages.json`; building the reader fails when a part has no text; the texts of React and Next.js equal those of the installed packages.
8. The change holds no address of the owner. Somebody looks at that by hand before the merge.

## Risks

| Risk | What is done |
|---|---|
| **The notice says less than a law asks** | It says that it is no lawyer's work. The owner has somebody look at it before the announcement |
| **Supabase or Vercel changes what it logs** | The page links their own notices and promises only what we can see |
| **A passage is forgotten when a later item keeps more** | The tests of section 5, and the list there |

## Departures from the parent

- **No longer behind everything else.** The site is open, so the notice waits only for the button that deletes an account.
- **The picture's address stays named.** The parent wanted it gone, but Supabase writes it itself at each sign-in, twice.
- **`/licences` stays in this item, the guide leaves it.**
