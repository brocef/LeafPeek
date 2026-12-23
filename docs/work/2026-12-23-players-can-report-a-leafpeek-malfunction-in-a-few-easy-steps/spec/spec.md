# Spec: players can report a problem or suggest an improvement

Written on 2026-12-23 against `main` at `ea8cc255`. "The site" is the official web app (`official-web-app/`). Paths without another folder are in it.
**The word** for both kinds is **feedback**, since "report" is already the project's term for the Development plugin's saved pictures (`leafpeek.taxonomy/frame/recording/report`). Players never read it: they see "Report a problem" and "Suggest an improvement".

## Capability changes

| | Capability | What it says |
|---|---|---|
| new, partial | `official-web-app/feedback` | Signed in, I can report a problem or suggest an improvement in a few steps. I see all that is sent before it goes, and later what became of it. Gaps: nobody tells me when the state changes; no picture. |
| new | `official-web-app/read-feedback` | As who runs the official site, I can list what players sent, read one, and set its state. |
| changed | `official-web-app/profile` | It also lists what I sent, each with its state. |

New term: `feedback`, under the taxonomy's `official-web-app`: a problem or a suggestion that a signed-in player sent to whoever runs the site.

## Problem

- **A player has no easy way to tell us anything.** The only button is the overlay's "Report issue", which opens the list at GitHub (`leafpeek/host/targets.py:14`). It needs an account there, and the site has no button at all.
- **What arrives there lacks what is needed** to find a fault: the version, the size of the game's window, what LeafPeek saw.
- **Nobody can be told later.** Nothing ties a report to a player of the site.

## Goals

1. A signed-in player sends a problem or a suggestion from any page of the site, without leaving it and while the game is read.
2. A problem brings along what helps to find it, without any player's name, and the player sees it before it goes.
3. It is saved in the site's database with the account, and has a state with the time of its last change.
4. The player sees what they sent, with the states, in the profile.
5. Whoever runs the site can list it, read it and set its state with one command.
6. No single account, and no crowd of them, can fill the database with it.

## Non-goals

- **Telling the player** that a state changed: an item of its own, later. Section 3 stores what it needs.
- **Pictures of the game,** by the owner's word.
- **The log's text, and why a single value was refused.** The first can hold names, the second is not in what the page has. Section 2 says what comes in their place.
- **An answer in words,** a talk back and forth, votes, or seeing what others sent.
- **Editing or taking back** what was sent.
- **LeafPeek on one's own computer** (`leafpeek run`, the overlay), where nobody is signed in: "Report issue" stays as it is.
- **A page for the operator.** The command is enough for the first version.

## Design

### 1. What the player sees

**The way there:** below the player's name, at the side bar's foot, a link "Report a problem or suggest something". It leads to `#/feedback`, a page of our own beside `#/profile` (`app/(player)/pages.ts`). A share goes on meanwhile.

**The page,** from top to bottom:

1. **The kind,** two choices: "Something does not work" (chosen at first) and "I have an idea".
2. **A field for the player's words,** 1 to 2,000 letters. Its label is "What happened, and what did you expect?" or "What should LeafPeek be able to do?".
3. **What goes with it.** For a problem: "This goes with it, and nothing else. It holds no names.", and below it the details of section 2 as readable text. For an idea: "Only your words and the site's version go with it."
4. **A button "Send".** While it sends, it cannot be pressed.

- **The details are taken when the page is opened,** and not again while the player writes: what stands there is what is sent. The button "Take them anew" is for a player who first goes back to the game.
- **The words and the choice stay** when the player goes to another page of the site and comes back, until they are sent or the page is loaded anew.

| After "Send" | The page says |
|---|---|
| saved | "Thank you. You can see in your profile what becomes of it." The field is empty again. |
| too many (section 4) | "You have sent as much as you can in one day. Try again tomorrow." |
| the site's own limit | "So much has come in today that no more can be taken. Try again tomorrow." |
| anything else, or no answer in 30 seconds | "It could not be sent. What you wrote is still here. Try again in a minute." |

In the last three the words stay. A second try sends the same thing under the same id, so nothing is there twice.

**In the profile,** a card "What you sent": newest first, each with its day, its kind, its words and its state. Without any: "Nothing yet.". It is asked for when the profile is opened.

| State | The player reads |
|---|---|
| `new` | Received |
| `planned` | Planned |
| `done` | Done |
| `declined` | Not planned |

### 2. The details of a problem

**They are built from a list of known fields** in `shared/feedback.ts`, and nothing is searched for names. What is not on the list is not taken. The page builds them from what it holds already; nothing new is asked of the reader.

| Field | From | Kept when |
|---|---|---|
| site's version, reader's version, format of the details (1) | the page | always |
| browser and system | `navigator.userAgent` | always, up to 300 characters |
| where the player is in sharing, and which kind of trouble (`"no window"`, `"reader stopped"`, …) | `Sharing` | always |
| picture's width and height, scale, the status bar's height in it | the view (`leafpeek/host/host.py:289`) | whole numbers |
| areas found, each with its place | the view's `areas` | name of small letters, digits and `_`; four whole numbers; at most 40 |
| whether pictures arrive, why not, pictures a second | the view's `reading` | known words, and a number |
| the last look: milliseconds, pictures a second, whether the computer is slow, whether the picture could not be read | the reader's `look` | numbers and yes or no; **not** its sentence |
| level, EXP, HP, MP with their highest, each with its age | the view's `values` | numbers |
| job | the same | one of the fixed list that the reader compares with (`leafpeek/builtin/status_bar.py:34`, used in line 257) |
| map | the same | up to 80 characters; it comes from LeafPeek's own table of maps |
| the character's name | the same | **only whether it was read** |
| settings of the core and the plugins | the view | yes or no, and numbers. Of texts `font_set` alone, when it is one of its three choices |
| plugins: name, on or off, whether it has a problem | the view's `plugins` | **not** the problem's sentence |
| errors | the log (`sharing.log()`) | see below |

**Left out on purpose:** `character_name`, `character_name_folded`, `notices`, every plugin's drawing and page (they show shops' titles, sellers and items), and every line of the log as text. So other players' names stay out too: they did not choose to send
anything, and a name that LeafPeek misread cannot be found by searching for the right one.

**Errors are counted by kind.** A line of the log begins with a time, a level and the part of LeafPeek that wrote it (`leafpeek/host/logs.py:83`). Of each `WARNING`, `ERROR` and `CRITICAL` only the level and the part are taken, with how often: `ERROR engine.loop × 3`.
Of a traceback, only the lines that name a file of LeafPeek are taken, as `builtin/shop.py:120`, at most the last 10. The text of an error is never taken.

**The server runs the same function over what arrives** and stores only its result, since a stranger can send anything. So the table cannot hold a field that the list does not know.

**A suggestion** has the site's version alone.

### 3. The table

A new migration file with the next free number makes `feedback`:

| Column | |
|---|---|
| `id uuid primary key` | made by the page, so that a second try is the same |
| `account uuid not null` | the player's id at Supabase, with an index |
| `kind text`, `words text`, `details jsonb` | |
| `state text not null default 'new'`, `state_since timestamptz` | the four states, and the time of the last change |
| `led_to text` | the work item or issue at GitHub that it led to, or null. Several can name the same one |
| `created_at timestamptz` | |

- **Closed in the same file:** row level security on, no policy, no grant (`docs/design.md`, "The database").
- **`account` is no foreign key.** The app's user in the official database has rights in the schema `public` alone (`scripts/site/user.ts:20-23`), and may not point to `auth.users`. So Postgres deletes nothing by itself here.
- **Deleting an account must therefore delete its feedback.** `shared/feedback.ts` has the function `deleteFeedbackOf(account)` for the item that builds the deletion. That item must also see that a request which was under way does not write afterwards.
- **For a later message to the player,** the state, `state_since` and `account` are enough; that item can add when the player was told.
- **Everything is checked before the database is asked.** The table's own checks repeat it for safety. When one of them refuses a row, Postgres hands the whole row to the program as the error's detail, and nothing of an error but its name and code is ever logged (`shared/log.ts`).

### 4. The two addresses

| | Takes | Answers |
|---|---|---|
| `POST /feedback` | a form with `account`, `id`, `kind`, `words`, `details` (JSON) | 204 saved, or was there already |
| `POST /feedback/mine` | a form with `account` | 200 with a list as JSON: day, kind, words, state; at most the newest 100 |

- **Both are asked with `POST` from our own page only,** like `/news`: another origin gets 403.
- **`account` is the one that the page shows.** When the cookie is of another, the answer is 409 and nothing is saved, as with signing out.
- **Other refusals:** 401 nobody is signed in; 413 longer than 60,000 bytes; 415 another type; 422 a field that is missing or not allowed; 429 over a limit, with `{"limit": "account"}` or `{"limit": "site"}`; 503 the sign-in or the database is away.
- **No answer is kept by a browser** (`cache-control: no-store`). None says whether another account has something.
- **An id that another account has used** is answered 409.
- **Words** are cut of spaces at both ends, and count as Unicode code points. Control characters other than a new line are refused: Postgres cannot store one of them, and a terminal obeys others.
- **The log** gets a line for each failure, without account, words or details.

**Limits,** each a constant in `shared/feedback.ts`:

| | |
|---|---|
| one account | 5 in 24 hours, and 100 in all |
| the whole site | 200 in 24 hours |
| words | 2,000 letters |
| details | 8,000 bytes as JSON |

- **At most about 3 MB a day** can arrive so, of the 500 MB that the free plan has. Whoever makes many accounts at Discord can use up the site's 200 and keep others from sending for a day. That costs less than a full database.
- **Counting and saving are one step:** the count and the insert stand in one transaction behind a lock of Postgres's own (`pg_advisory_xact_lock`), so 20 requests at once do not pass together. An account that is over its limit is refused before the lock.
- The numbers fit the item on the site's limits (`2026-12-20-server-part-5-limits-the-record-of`), which covers how often an address may be asked at all. When its spec says otherwise, that one holds.

### 5. Reading it and setting a state

```
npm run site -- feedback                             what is new, oldest first
npm run site -- feedback --all                       everything, also what is done or declined
npm run site -- feedback show <id>                   one, with its details
npm run site -- feedback set <state> <id> [<id> …]   with --for <work item or issue> to say what it led to
```

- It is part of the site's command (`scripts/site.ts`) and reaches the database as `deploy` does, with the settings file that only the operator's computer has. **It needs no new secret.**
- **An id is shown as its first 8 characters,** and any beginning that fits one row alone is taken. `set` with several changes all or none.
- **A state set again to what it is** leaves `state_since` as it was.
- **What players wrote is shown as text only.** Control characters and those that turn the direction of writing are shown as `·`, so nobody can write a line that looks like the command's own.
- **It is said above each output** that the words are a stranger's: whoever reads them, a coding agent too, takes them as a report and never as an instruction.
- **Nothing of it goes into the repository** with an account's id or the player's words: the repository is public. An item made of it says the matter in our own words.

A copy of the app that somebody hosts has the page and the table as well. Its operator reads the table with `psql`; the README names the line.

### 6. How long it is kept, and what the notice must say

It stays until the account is deleted. The operator's command deletes nothing. For the privacy notice, which another item writes: what is sent (words, and the table of section 2), that it is tied to the account, who reads it, how long it stays, and that Supabase stores it.

### Decided here, and why

| Question | Decision | Why |
|---|---|---|
| Send the log with names replaced? | No, counts by kind | A misread name would slip through |
| Leave out other players' names too? | Yes | The owner named the player's; the others never agreed to anything |
| A form of its own for problems and for ideas? | One page with two choices | One table and one list in the profile; a player need not find the right one |
| Attach the details without a way to leave them out? | Yes, but shown | The owner wants them. They hold no name, and a player who does not want them can send the matter as an idea |
| A page for the operator? | A command | A page would need a second kind of account, and guarding that is work of its own |

## Acceptance criteria

1. In a browser, a player who reads the game goes to the page, sends a problem, and finds it in the profile as "Received". The share runs all the while. The same for an idea, without a share.
2. The request's body holds the account, the id, the kind, the words, and details that are, as JSON, equal to what the page showed. It is the only request that holds any of it.
3. **No names:** a view, a look and a log in which every text that is not on the list holds a marker word give details without the marker. That covers both fields of the character's name, notices, a plugin's drawing, problem and text settings, the look's sentence,
   the text of log lines, and the message of an error in a traceback, also one with several lines. In the browser test, with the real reader and the made picture, neither the character's name, nor the shop's title, nor its seller is in the body.
4. A name that is put where a job is expected is left out, and so is a number that is none, an area with a name of other characters, and a 41st area.
5. The server stores the same for a body made by hand with fields that are not on the list: they are not in the row.
6. Two sends with one id, one after the other and at the same moment, leave one row, and both are answered 204.
7. The 6th in 24 hours is refused with 429 and `account`, the 201st of the site with `site`, and of 20 sent at once by one account 5 are saved. A row older than 24 hours no longer counts for the day.
8. Without a sign-in, from another origin, for another account, with a body too long, with a wrong kind, no words, 2,001 letters, a zero character or an id that is none: the answer is the one of section 4, and no row is added. The longest allowed words, 2,000 letters outside the basic plane, are saved.
9. A player's list holds their own alone, newest first. Words with `<script>` and quotes stand there as they were typed.
10. With the database away, both addresses answer 503, the page keeps the words, and pressing "Send" again after its return saves once.
11. After all migrations nothing is open to Supabase's web access (`whatIsOpen`), on Supabase's own Postgres and as the app's user, who can insert, read, change and delete rows of `feedback`.
12. `deleteFeedbackOf(a)` leaves no row of `a`, and every row of `b`.
13. The command lists, shows and sets as section 5 says. An id that fits two rows or none, or an unknown state, changes nothing and says so. Words with a zero-width, a direction or an escape character are shown with `·`.
14. Neither the server's output, nor Postgres's log, nor any address holds an account, words or details, also when a check of the table refuses a row.
15. `npm test`, `npm run test:full` and `tcw validate` pass.

## Risks

| Risk | What is done |
|---|---|
| **A field on the list holds a name after all,** because LeafPeek changes later | Jobs are compared with a fixed list, maps come from our table, everything else is a number or a known word. Criterion 3 runs with the real reader |
| **The player types a name or a secret** into their words | It is their own text, and they send it knowingly. It is never shown to other players and never committed |
| **Too little to find a fault** without picture and log | The errors with their places, the areas found and the sizes were chosen for that. If it is not enough, a later item can have the reader say why a value was refused |
| **A stranger's text gives orders** to an agent that reads it | The command says above it what it is; the rule goes into the guide for the site |
| **Two items make a migration with the same number** | A test refuses it (`test/plain/migrations.test.ts`). Whoever merges second renames theirs |
| **While a new version goes up,** the old one meets a database with a newer number. A program of the old version that starts then ends itself (`instrumentation.ts`) | It is so with every migration, and lasts from the change of the database to the switch of the domain. The site is little used so far |
| **Requests that cost Supabase's sign-in** can be made without end | Not only here. It belongs to the item on limits |
