# Spec: deleting the account, and the data in this browser

Written on 2026-12-23. "The parent" is `../../spec/spec.md`; "the notice" is `../2026-12-20-server-part-10-for-operators-docs/`, whose section 1 lists all that is kept; "saving" is `../2026-12-22-plugins-data-saved-in-the-browser-one/`, looked at on its branch `keep-in-browser`, last at `b120b957`.
Paths are in `official-web-app/` unless they say otherwise. **Tried** means: tried for this spec against the tests' own sign-in program (2.200.0) and a made-up Discord.

## Capability changes

| | Capability | What it says |
|---|---|---|
| new | `official-web-app/delete-my-data` | I delete my account with everything that the site keeps about me, or only what LeafPeek keeps in this browser, the second also without signing in. |
| changed | `official-web-app/profile` | The gap "I cannot delete my account there yet" goes. |
| changed | `official-web-app/kept-between-visits` (comes with "saving") | The gap "no button that removes them" goes. |
| changed | `apps/reader-in-browser` | A page can delete what the reader kept in the browser, for one player or for all. |

## Problem

- **Nobody can leave.** An account can be deleted only by the owner, by hand, at Supabase. The owner on 2026-12-23: "Just add a delete button. Easier than fielding emails."
- **What "saving" keeps stays on a shared computer,** also after signing out, and only the browser's own settings remove it.

## Goals

1. One button and one question, and nothing of the player is left at the site and in this browser, but for the two things that section 1 names: a sign-in that was broken off, for about a day, and logs.
2. Nobody can delete another's account.
3. A failure at any point leaves something that the player understands and can repeat.
4. The data in a browser can be deleted alone, by whoever sits there, signed in or not.

## Non-goals, and who brings them

| Left out | Where |
|---|---|
| Deleting one session, a plugin's history, or all history with the account | 27 and 29, where records and history begin |
| A copy of the data before deleting | 10. Until then the question says that nothing can be brought back |
| Rows of ours that belong to a player | None yet. Section 3 says what each later table must do |
| Taking LeafPeek away at Discord | The player, in Discord's settings. We keep nothing with which we could do it |

## Design

### 1. What goes, and what remains

| | When the account is deleted |
|---|---|
| At Supabase: `users`, `identities`, `sessions`, `refresh_tokens` | gone at once, in one transaction *(tried)* |
| Cookies, `leafpeek:<part>` and its mark in this browser | gone |
| Sign-ins on other devices | refused at the next request *(tried)* |
| **Data in the player's other browsers** | **stay there** until they are deleted there. The question says so |
| A sign-in broken off after Discord (`flow_state`) | stays a day or somewhat longer *(tried: deleting does not take it)*. The notice says so |
| Logs at Vercel and Supabase | at most a day, as the notice says. The deletion itself is a line in Supabase's, with the account's id |
| Backups | none today. Whoever builds them says in the notice how long a deleted account stays in one, and deletes it again after putting one back |
| The permission at Discord | stays, and holds nothing of ours |

**The same player can come back** and gets a new account *(tried)*. The part of a browser's storage is made from the Discord id (`shared/part.ts`), so a browser that still holds data shows them again. That is right for the player, and the question says that other browsers keep theirs.

### 2. What the player sees

**In the profile,** a card "Your data":

- **"Delete my account"** opens a question in the same card, with the focus on "Keep my account":

  > **Delete your account?** This deletes your account here, and what LeafPeek keeps for you in this browser: settings, shop visits and sessions. It cannot be brought back.
  > Your other devices are signed out. What LeafPeek keeps in browsers there stays, until you delete it there: leafpeek.app/privacy has a button for that.
  > [Keep my account] [Delete everything]

- **"Delete my data in this browser, and sign out"** has a question of its own. It names the size, and that the account stays.
- **No second sign-in, and no word to type.** Whoever sits at a signed-in browser can do harm only to a name and data that they could also delete in the browser's settings. When the account holds history (child 29), that item looks at this again.

**While it goes on** the card says what is done. Then the page goes to `/sign-in`, which says "Your account is deleted, and so is what LeafPeek kept in this browser."

### 3. The server's part

`POST /delete-account`, in `shared/sign-in.ts` as `deleteAccount(request, asked)`.

1. **Only our own pages may ask:** the check of `Origin`, and a short form, as for signing out.
2. **It asks Supabase whose cookie this is** (`currentPlayer`). **That id, and no other, is deleted.** The form names the account that the page shows, and only stops the deletion when the two differ.
3. **It deletes** with the secret key: `auth.admin.deleteUser(id)`. Not the "soft" kind, which leaves a row.
4. **Supabase does the rest in one transaction** ([source](https://github.com/supabase/auth/blob/v2.200.0/internal/api/admin.go)): all goes, or nothing.

| What came back | Answer | The page |
|---|---|---|
| deleted, or `user_not_found`, whether at this call or already at the question whose cookie it is | 204, and every cookie of ours is taken away | goes on with the browser's part |
| nobody is signed in | 401 | section 5 |
| another account than the page's | 409 | loads anew, and shows that account. Nothing is deleted |
| no answer from Supabase, before or in the middle, or any other refusal | 503 | "LeafPeek got no answer, and does not know whether your account is deleted. Try again in a minute." |

**A lost answer** is why `user_not_found` counts as done already at the first question. For a good pass Supabase tells an account that is gone (`user_not_found`) from a sign-in that has ended (`session_not_found`). `currentPlayer` makes "nobody" of both, so `deleteAccount` reads the code itself. When the pass had run out before the first press, or runs out before the second, nobody can tell, and the answer is 401.

**Why nobody can delete another's account**

- The id comes from a pass that Supabase has just confirmed, never from the page.
- With a player's own pass Supabase refuses the administrator's address: 403, `not_admin` *(tried)*.
- The secret key never leaves the server. Another site cannot send the form: its `Origin` is wrong, and the cookies are `SameSite=Lax`.

**What the server needs**

- **On the official site** nothing new: `SUPABASE_SECRET_KEY` is there. *Assumption:* Supabase takes a key that begins with `sb_secret_` for this call. Its [guide](https://supabase.com/docs/guides/getting-started/api-keys) makes the administrator's client with such a key, but the tests' sign-in program knows only the older kind. So it is tried once on the real site (QA plan, step 1).
- **In Docker** the app has no such key (`compose.app.yaml`: `not-used-in-docker`). `container/start.ts` makes one: a pass for the role `service_role`, signed with `LEAFPEEK_SECRET` *(tried)*. The app then holds that secret; it already has the database's password, with which one can do more.

**For later tables of ours**

- Each that belongs to a player has `references players (id) on delete cascade`, and `players` points to `auth.users (id)` in the same way. So the one call takes them along, and there is no order of steps that a crash could break. The state "deleting" that the old request wanted is not needed.
- Players' reports (`2026-12-23-players-can-report-a-leafpeek-malfunction-in-a-few-easy-steps`) go the same way.
- **Why `players` stands between:** the site's own database user, `leafpeek_app`, may not point to `auth.users` at Supabase *(tried for the item of the players' reports, on Supabase's own Postgres image: 42501)*. So the operator makes `players` once, in Supabase's SQL Editor. That item (`2026-12-23-players-can-report-a-leafpeek-malfunction-in-a-few-easy-steps`, section 3 of its spec) brings the table and the text for it. Deleting the account needs neither.

### 4. The browser's part

**In the library,** beside `openStore` (`web/library/src/reader/store.ts`), without a word about accounts:

| Function | What it does |
|---|---|
| `keptParts()` | the parts that this browser holds, by the names of its databases |
| `deleteKept(part)` | deletes one, settled when it is gone. It says nothing of waiting (changed while it was built): the browser need not tell that a hanging worker blocks it, so the page looks at the clock |

- **No lock is needed.** A reader in another tab lets its database go as soon as somebody deletes it (`onversionchange` in `store.ts`), and writes nothing back. So the browser waits for a save under way, and then deletes.
- **Data that somebody deleted are no failed save.** `last()` in `keeping.ts` answers null for them already, with a test, so no page asks "Leave without saving?".
- **A tab that waits for the lock** gets it when this tab's reader ends, and `openStore` makes a new database *(not tried)*. So the other tabs are told first, and the page deletes once more just before it goes to `/sign-in`.
- **A tab whose reader is stuck** holds the database. After 10 seconds the page says "Another tab of LeafPeek still uses the data. Close it." It goes on waiting, and is done as soon as that tab is gone.

**The order for the account:** the server first, then the browser.

1. The page stops following the news, so that it does not leave in the middle.
2. The server deletes the account. **Until it has said so, nothing else has happened:** the reader reads on, and a failure costs nothing.
3. The page tells the browser's other tabs that nobody is signed in (`app/tabs.ts`); they ask the server and leave. Then it ends its reader without a last save.
4. It deletes the database, then the mark, looks once more for a database, and goes to `/sign-in`.

The other way round, a Supabase that is away would leave a player with an account and without data.

**For the data alone:** the reader ends without a save, database and mark go, and then `POST /sign-out`. That works also while Supabase is away.

### 5. When something is in the way

| What | What the player finds |
|---|---|
| **Supabase is away before it** | Account and data are as they were. "Try again in a minute" |
| **It goes away in the middle** | Either all is deleted or nothing. The page keeps the question open, shows the account number, and does not follow the news until the next answer: else it would leave for `/sign-in` with the data still here. The next press deletes, or learns that the account is gone, and goes on |
| **Nobody is signed in at the second press** (only when the pass ran out, or somebody signed out elsewhere) | The page leaves the browser's part alone (changed 2026-12-23: nothing here goes before a 204; `/privacy` has a button for it), and `/sign-in` says: "You are signed out. We could not find out whether your account was deleted. Write to `<contact>` with your account number, and we will look." It does not send the player to sign in: that would make a new account when the old one is gone |
| **Nobody is signed in at the first press** | Nothing is deleted. The page leaves for `/sign-in`, as with any ended sign-in |
| **The page is closed after step 2** | The account is gone, the data in this browser are not. The button on `/privacy` deletes them |
| **The browser refuses to delete** | "Your account is deleted. This browser did not delete LeafPeek's data: `<why>`. Delete the data of this site in the browser's settings." |

**Other places**

- **Other tabs of this browser:** leave within a second, without a question.
- **Another device:** its page leaves when the player comes back to it, else within 6 minutes (parent, criterion 46). Its reader saves once more, into that browser.
- **A reader that is running** never holds anything up, here or there.

### 6. The data in this browser, for anybody who sits there

**A section on `/privacy`,** "What LeafPeek keeps in this browser", which works signed out:

- It says "LeafPeek keeps data of 2 players here, 3 MB in all", or that there is nothing. It cannot say whose: the names are checksums.
- **"Delete all of it"** asks once, and says that it is the data of every player who used LeafPeek in this browser. Accounts and sign-ins stay.
- It takes the parts from the databases' names and from the marks, so a mark without data goes too.
- **It gives nobody a new power:** the browser's own settings do the same.

**What another person at the same computer can read**

| Who | What |
|---|---|
| **Uses the same browser profile,** the player signed out | With the browser's developer tools: settings, shop visits with prices and sellers' names, sessions with level, EXP and mesos. The pages themselves show none of it without the player's sign-in |
| **The same, the player still signed in** | Everything in LeafPeek, as the player; and they can delete the account |
| **Another user of the computer,** with an own sign-in to the system | Nothing, as long as they are no administrator |
| **Anybody with the player's files** | A log that was saved |

The data are not encrypted. A key would have to lie beside them, or at the server, without which LeafPeek must still read.

## Acceptance criteria

Data and players are made up. "Browser" is Chromium without a window.

1. After "Delete everything", no row of any table in `public` and `auth`, but for the note of a sign-in that was broken off (`flow_state`), holds the account's id, the Discord id or a name of the player. `indexedDB.databases()` has no part of theirs, `localStorage` no mark, and the browser no cookie of ours. `/sign-in` says that it is done.
2. The old cookie, and that of a second browser, are nobody at the next request. The same Discord player gets another account id.
3. With the cookie of A and the account number of B in the form: 409, and both accounts are there. From another site, without `Origin`, as a GET, or as another kind of form: 403, 405 or 415, and nothing is deleted. With A's own pass, Supabase's administrator address refuses.
4. With Supabase refusing connections, answering 500, or never answering: 503 within 15 seconds, no cookie changes, the data in the browser are the same, and the reader reads on.
5. When Supabase deletes and its answer is lost, the page stays, also when the news says "nobody". A second press is answered 204, and the browser's data are gone. With a pass that ran out in between it ends at `/sign-in` with the sentence of section 5.
6. While another tab reads, or waits for its turn to read, both deletions finish; that tab leaves, or says that nothing is kept, without asking whether to leave unsaved; and 5 saves later no database is there again. With a reader that is stuck, the page says so after 10 seconds and is done when that tab is closed.
7. The page closed right after the server's answer: `/privacy`, signed out, says that there is data of one player and deletes it.
8. With two players' data in a browser, the profile's button takes one part and signs out, also while Supabase is away. That on `/privacy` takes both.
9. In Docker the button works, and no output holds the key, an id or a name. The one exception: when a deletion fails inside the sign-in program, its log names the account's id.
10. "Keep my account", Escape and leaving the page delete nothing.

## Risks

| Risk | What is done |
|---|---|
| **Pressed by mistake, nothing brings it back** | The question names what goes, and its first button keeps |
| **A later table forgets the reference** | Criterion 1's test looks at all tables, not at a list |
| **Somebody switches Supabase's audit log in the database on.** Its rows outlive the account *(tried)* | It is off, and `docs/official-site.md` says why it stays so |
| **A browser without `indexedDB.databases()`** | The marks name the parts too. Chrome and Edge, where LeafPeek runs, have it |

## Departures from the parent

| The parent | Here | Why |
|---|---|---|
| Built after the file of all data and the first upload (10, 32) | After "saving" alone, and online together with the notice | The site is open. There is no history at the server yet that could be forgotten |
| "Remove my data" stops the reader and takes the lock | No lock | The browser itself waits for whoever has the database open, and the reader already lets go |
| It says first how many records were never sent | It says the size | Nothing is ever sent yet. Child 29 adds it |
| Also deletes one session, a plugin's history, all history | Not here | There are no records yet |
