# Spec: new accounts agree to the terms and read the privacy policy

Paths are in `official-web-app/`. Line numbers are those of commit 43921eb1.

**Changed after two reviews on 2026-12-26.** The largest change: no account is deleted by itself any more. The request says "after 7 days"; "Accounts without an answer" says why that is gone.

## Capability changes

- **New:** `official-web-app/agreement`, agreeing to the terms before I use the site, or declining.
- **Changed:**
  - `sign-in`: what the page says before the button, and what follows the first sign-in.
  - `privacy-notice` and `terms-of-use`: their titles, what is newly kept, and who agrees when.
  - `delete-my-data`: a second place to delete the account, which leaves the browser's data.
  - `feedback`: nothing can be sent before agreeing, while what was sent can still be seen.
  - `profile`: the titles of its two links.

## Problem

- A sign-in ends with cookies and leads straight to `/` (`shared/sign-in.ts:164`). There the player gets the whole interface (`app/(player)/page.tsx:17`).
- The account exists at Supabase from the moment Discord sends the player back. We cannot ask before that: until then nobody knows whether the account is new.
- Nothing of ours records that a player accepted anything. `test/database/kept.test.ts` lists every column that we have.

## Goals

- A new account agrees before it gets anything of the player's site, and the server enforces that.
- Declining is one press for whoever has nothing to lose. Nobody loses reports by one press.
- What was agreed to, in which words, and when, can be shown for as long as the account exists.
- Nobody has to agree in order to see or delete what they sent before.
- The whole can be merged and stay off until the texts are approved.

## Non-goals

- No check of anybody's age beyond the box, and no parent's agreement. The lawyer is asked about the second.
- No record of the internet address or the browser that agreed.
- No deletion of accounts by a clock.
- No new way to delete a single report. Today a report goes with the account, and only its picture goes alone. That stays.
- No message to players about small changes of a text.
- No copy of the site asks anything.

## Design

### Who is asked

A signed-in account is asked when all of these hold, looked at in this order:

1. The site is the official one.
2. The agreement is switched on (next section).
3. The account was made at or after the time set there, or existing accounts are asked too.
4. It has not accepted a version of each text that still counts.

**Only the fourth needs our database.** So nothing is asked of it while the agreement is off, on a copy, or for an existing account that is not to be asked.

Supabase names the time at which an account was made each time we ask who is signed in (`created_at` of its user). `currentPlayer` hands it on. So existing accounts need no entry of their own.

### The switch

One place in the repository, `scripts/site/agreement.ts`, holds three values. `npm run site -- deploy` hands them to the new version as settings, as it does `LEAFPEEK_VERSION` today (`scripts/site/deploy.ts:95`). The owner types nothing at Vercel.

| Value | Setting | Today | What it does |
|---|---|---|---|
| `on` and `since` | `LEAFPEEK_AGREEMENT_SINCE` | off | A time. Accounts made from then on are asked. While it is off, the setting is not handed over and nobody is asked |
| `existing` | `LEAFPEEK_AGREEMENT_EXISTING=yes` | off | Accounts from before are asked too |

- **They are settings** so that tests can switch them on in a finished build.
- **A wrong value stops the app at its start,** as every wrong setting does (`shared/settings.ts`): a time that is none, a word other than `yes`, or `EXISTING` without `SINCE`.
- **`SINCE` always lies a little before the new version goes online,** since the command refuses a time in the future. So some accounts are made after `SINCE` and still get the old version. They are asked at their next visit, and may have sent a report by then. "Declining" counts with that.

### A switch that is lost

If the setting got lost on its way, everybody would get in unasked, and nothing would look wrong. So `npm run site -- deploy` looks.

**Before anything is sent** (step 1) it stops when:

- `since` lies in the future, since accounts made until then would slip through;
- the agreement is on while the current number of a text is 0, the placeholder. The app itself does not refuse that, so that tests can run before the lawyer's texts are there.

**Before the domain moves** (steps 4 and 5) it stops when:

- the table `agreements` holds a row that is older than `since`. Then somebody has moved the time to a later one, and accounts from in between would slip through;
- `/sign-in` of the new version does not show the sentence about agreeing although the agreement is on, or shows it although it is off.

**After the move** (step 7) it asks https://leafpeek.app for that sentence once more.

**Switching it off on purpose** is a commit that sets `on` to off and leaves the time. When `agreements` holds rows, the command says so in a "NOTE:".

**The check of `/terms` changes too.** Today it looks for words of the placeholder (`scripts/site/ask.ts:57`), which the lawyer's text will not have. It then looks for the number of the text and for whom to write to.

### Going back to an earlier version

`vercel rollback` brings back a version with the settings that it was given.

- **To a version before this one:** nobody is asked, and accounts made meanwhile use the site. The database goes on working, since the migration only adds a table. The rows stay.
- **The older privacy text does not name those rows.** So go forward again soon.
- **Once the site is forward again,** those accounts are asked, because `since` has not moved. Whoever has sent something by then does not lose it at one press.
- **To a version with an older number of a text:** whoever accepted a newer one is not asked, because a higher number counts too.

`docs/official-site.md` gets these points beside its others about going back. It also says to bring versions online with the command alone, and never with a button at Vercel, where nothing looks for the setting.

### The versions of a text

**Each text has a number, and the number stands for exact words.** The lawyer's texts are number 1. Today's placeholders are number 0: they may change freely, and nobody can be asked to agree to them.

Every text from 1 on stays in a file of its own (`app/terms/versions/1.tsx`, `app/privacy/versions/1.tsx`), also when a newer one follows. `shared/agreement.ts` holds one entry for each:

| Entry | Example |
|---|---|
| number | 1 |
| the exact words of its box | "I am at least 16 years old, and I agree to the Terms of Service." |
| for the privacy policy: `box` or `sentence` | `box` |
| checksum | over the three above and the text |

- **The checksum** is taken of the words as a reader gets them and of where the links lead, with the day at the top. It is not taken of the HTML, so another look of the page changes nothing.
- **A test works it out again for every entry** and fails when it differs. Its message says: give the text a new number.
- **So every change of the words gets a new number,** also a corrected letter. Whether people are asked again is a decision of its own:

`STILL_COUNTS`, in the same file, holds the oldest number of each text that still counts. It is 0 today, and 1 as soon as the lawyer's texts are in. Raising it asks everybody who accepted only an older one. That is the owner's decision, and never follows from a new number by itself. A test fails when it is above the current number.

**Two things on the page stand outside the checksum:**

- **Whom to write to.** It comes from `LEAFPEEK_CONTACT`, and the repository never holds that address (`docs/design.md:341`). So it cannot be kept in the text's file. The test draws each text with a made-up address in its place. Another address is no new version: it changes nobody's rights or duties. No record says which address stood there on which day.
- **The button that deletes what is in this browser** (`app/privacy/DataHere.tsx`), which the privacy policy has to carry. The text marks its place.

**A numbered text shares no words with another page.** Today the official notice and that of a copy have a part in common (`app/privacy/shared.tsx`). A change made for copies would change a text that people agreed to. So a numbered text holds all its words itself.

### The page

It is drawn at `/`, in the place of the interface, as one card. Agreeing and declining need no script. From top to bottom:

1. **"Before you go on"**, as the heading, and the reason if somebody was sent here by a refusal.
2. **The box for the terms,** unticked: "I am at least 16 years old, and I agree to the Terms of Service."
3. Below it: "If you are under 16, press "No, delete my account"."
4. **The box for the privacy policy,** unticked: "I have read the Privacy Policy."
5. **"Continue".**
6. **"No, delete my account"**, as large, in a form of its own, so that no box has to be ticked for it.
7. **"Sign out"**, for whoever wants to decide later.
8. **"Your account number is …"**, since the privacy policy asks for it in letters to us.

Each text is linked and opens in a new tab.

**Whoever is asked about one text only** sees that text's part alone, under "Our Terms of Service have changed." or "Our Privacy Policy has changed."

### The privacy policy: a box or a sentence

Whether a box "I have read" is right is the lawyer's to say. One value decides it, `box` or `sentence` in the entry of the current number:

- **`box`**, as the drafts have it: the box above, which must be ticked.
- **`sentence`:** "Our Privacy Policy says what we do with data about you.", with the link and without a box. Nothing has to be ticked for it.

The value belongs to the number, so it is always known which of the two somebody saw. Until number 1 is online it can be changed freely; after that it takes a new number.

### "Continue"

`POST /agreement` gets the boxes, the number of each text that the page showed, and the account number.

- **It checks as `/delete-account` does** (`app/delete-account/route.ts`): the request comes from our own page, and the cookie is of the account in the form.
- **It works out by itself what this account is asked,** and looks at the boxes for that.
- **It takes only the current numbers.** If a text got a new number after the page was drawn, nothing is stored and the page comes again.
- **For somebody who is asked about one text only,** the server fills in the other from the account's newest row. It takes neither from the form.

| What happened | What is stored | Where it leads |
|---|---|---|
| All is right, or it was stored before | one row, once | `/`, the interface |
| A box is missing | nothing | the page, which says which one |
| A number is not the current one | nothing | the page: "The text has changed since you opened this page. Please look at it again." |
| Nobody is signed in any more | nothing | the sign-in page |
| Another account is signed in in this browser | nothing | `/` of that account |
| Supabase or the database does not answer | perhaps the row | `/`: "We do not know whether your answer was saved. Try again in a minute." |
| The request came from another site | nothing | 403, as everywhere |

The boxes are also marked as required, so a browser says by itself what is missing.

### Declining

**One press deletes only a new account that was never used.** The server looks at the moment of the press:

- it was made at or after `SINCE`;
- it has no row in `agreements`;
- it has nothing in `feedback`.

**Everybody else has to tick "Delete my account and all that I sent" first.** The page shows that box above the button to them, and says that it cannot be brought back. This holds for existing accounts, for whoever is asked again, and for accounts made between `SINCE` and the new version that have sent something.

`POST /agreement/decline` checks the origin and the account number as "Continue" does, and deletes with the deletion that exists (`deleteAccount`, `shared/sign-in.ts:263`).

| What happened | Where it leads |
|---|---|
| The account is deleted, by this press or one before | cookies cleared; the sign-in page: "Your account is deleted. If LeafPeek kept something in this browser, it is still here: a button in our Privacy Policy deletes it." |
| The tick was needed and is missing | the page: "Tick the box first if you want to delete your account and all that you sent." Nothing is deleted |
| The account has agreed meanwhile in another tab | the same. `/` is then the interface, and nothing is deleted |
| Nobody is signed in any more (401) | the sign-in page: "You were signed out before, so this press deleted nothing." |
| Another account is signed in in this browser (409) | `/` of that account. Nothing is deleted |
| Supabase or the database does not answer (503) | `/`, still signed in: "We do not know whether your account is deleted. Try again in a minute." If it turns out to be gone, `/` leads to the sign-in page with `perhaps_deleted` |

- **The first sentence is `deleted_not_here`** (`shared/problems.ts:12`), worded so that it is also true for whoever has nothing there. A page without a script cannot delete what lies in the browser, and an earlier account of the same player can have left something. The existing `deleted` says that this is gone too, so it is not used here.
- **A gap of moments stays:** whoever agrees in one tab while the other is just deleting loses the account. They pressed the button for that themselves.
- **With the agreement off, and on a copy,** both new addresses change nothing and lead to `/`.

### What is refused until then

| Address | Until the agreement is stored |
|---|---|
| `/` | the page above, and nothing of the player's interface |
| `/feedback`, `/feedback/picture` | 403 with `{"agree": true}`. Nothing is saved |
| `/feedback/mine`, `/feedback/picture/delete` | open: people may see what they sent and delete pictures without agreeing to anything |
| `/news` | open: it says whose sign-in the cookie is and which version is online, and nothing else |
| `/sign-out`, `/sign-out/everywhere`, `/delete-account`, `/sign-in…`, `/terms`, `/privacy`, `/licences`, `/health`, `/robots.txt`, `/llms.txt` | open |
| `/reader/…` | open, as today for everybody without a sign-in. Vercel gives these files out, and no program of ours is asked |

All four addresses under `/feedback` go through `fromPlayer` (`app/feedback/answer.ts:13`). The check stands there once, and the two that send ask for it.

**When our database does not answer,** nobody can say whether an account that is to be asked has agreed. Then `/` shows the page that is shown today while Supabase is away, and `/feedback` and `/feedback/picture` answer 503.

### What somebody sent before

An account that has sent something sees the card "What you sent" below the page's own card. It is the one of the profile (`WhatYouSent`, `app/(player)/Feedback.tsx:52`), with the button that deletes a picture.

- **It needs a script,** as in the profile. Without one it says so, and whom to write to instead.
- **A single report cannot be deleted,** here as in the profile. The tick above deletes all.
- **What LeafPeek keeps in the browser** is not touched. It is there again after agreeing, and `/privacy` can delete it.

### Tabs that are open when existing accounts begin to be asked

Such a page still shows the interface, and goes on reading the game. Nothing interrupts a player in the middle of it. The first refusal comes when it sends a report.

- **The page then says:** "This was not sent. Our terms have to be agreed to first. What you wrote is still here: copy it if you want to keep it." Beside it is a button "Go there".
- **The button leads to `/`,** in the way in which the page is left today, which saves what was read. `/` says: "Please agree first. Then you can send your report."
- **It does not leave by itself,** since that would lose up to 2,000 letters that the player has just typed.
- **The same holds for a picture** whose report was saved just before.
- **A tab from before this version** does not know the refusal. It says that no answer came (`app/(player)/send-feedback.ts:161`), keeps the words, and shows the notice about a new version. So existing accounts should be asked only some days after this version has gone online.

### What is stored

A new migration, `0007-agreements.sql`, makes one table. It points to `players`, which points to the account at Supabase, so each row goes when the account does (as in `0004-feedback.sql`).

| Column of `agreements` | Meaning |
|---|---|
| `account` | whose it is |
| `terms` | the number of the Terms of Service that the player agreed to |
| `privacy` | the number of the Privacy Policy that the page showed: with a box, the player ticked that they have read it; with a sentence, it was only linked. It is no consent to anything |
| `agreed_at` | when "Continue" was pressed |

- **One row for each pair of numbers.** The first time counts.
- **A number that was filled in from an older row** was not shown again. It counts from the first row that has it. The migration's comment says this and what `privacy` means.
- **Row-level security is on, with no policy and no grant,** in the same file, as for every table (`docs/design.md`, "The database"). Supabase's own web access then gives nothing of it.
- **Nothing else is stored:** no internet address, no browser, no text of the box, which the number stands for.
- **An older row stays** beside a newer one, since the terms say that a change does not count for what happened before it.
- **The player's row in `players`** is made with it, if there is none. If the account is gone by then, Postgres refuses, and the outcome is that of "nobody is signed in".

### How the operator shows a record

`npm run site -- agreements <account number>` prints each row of the account: the time in UTC, both numbers, and for each number the exact words of its box, its checksum and the file with its text. It changes nothing. When there is no row, it says so.

`docs/official-site.md` names it under "When a player asks what is kept".

### Accounts without an answer

**They stay.** They can use nothing, and are asked at the next visit. The draft of the privacy policy says so.

An earlier form of this spec deleted them after 7 days, by the hourly call of `/health`. That is dropped:

- **A fault would have deleted players.** A row left behind in the table of the unanswered, a time of rollback in which nobody was asked, or a wrong `SINCE` could each have led the clock to an account in use.
- **It would not have reached all of them.** Supabase makes the account when Discord sends the player back to it, and only then sends the browser to us. Of a browser that never arrives we hear nothing, so such an account would have had no row either.
- **There is little to gain.** Such an account holds what Discord told and no report.

### What the pages say

**The sign-in page,** in the place of today's sentence about the terms (`app/sign-in/page.tsx:33`), before the button and with links to both texts:

> If you have no account here yet, this button makes one as soon as Discord sends you back: from then on we keep who you are at Discord, and when and from which internet address you signed in, as our Privacy Policy says. Before you can use it, we ask you to agree to our Terms of Service.

No page says that signing in is agreeing.

**The titles are "Terms of Service" and "Privacy Policy" everywhere:** on both pages, in every link and foot, in the profile, in the sentences of `shared/problems.ts` and the report form, in `/llms.txt` and the text for programs, and in the documents. Today they are "Terms of use" and "Privacy", also "privacy notice". This changes with the merge, whether or not the agreement is on, and on a copy too.

**The placeholder of the privacy text** gets what is newly kept and what happens to an account without an answer, so that it is true if the lawyer's text comes later than this code.

### A copy that somebody else runs

It asks nothing and stores nothing, also with the settings: its rules are its runner's, and we do not know them. The table is there and stays empty.

### Another way that was weighed

The numbers could stand in the account's own data at Supabase (`app_metadata`), which a player cannot change. That needs no migration and no question to our database at each page. But that data goes into every pass and cookie, and holds one state and no history. So: a table.

## Acceptance criteria

"On" means: a build with the official address, `LEAFPEEK_AGREEMENT_SINCE` in the past, and an account made after it. Each has an automatic test. 28 is also looked at by hand.

**Asking**

1. On, after a first sign-in, `/` holds both boxes, unticked, the line for people under 16, both buttons, "Sign out" and the account number, and nothing of the interface.
2. With both boxes, `POST /agreement` stores one row with both numbers and the time, and leads to `/` with the interface. Sent twice, there is still one row, with the first time.
3. With one box or none it stores nothing, and the page says which is missing.
4. With a number that is not the current one, lower or higher, it stores nothing, and the page comes again and says why.
5. An account whose row has a lower number of one text than still counts is asked for that text alone. After "Continue" it has both rows, and the new one holds the other text's number from the old one.
6. With `sentence` in the place of `box`, the page has one box and the link, "Continue" needs only that box, and the row holds the number of the privacy policy shown.
7. 1 to 4 and 10 work in a browser with JavaScript switched off.

**Existing accounts**

8. An account made before `SINCE` gets the interface, and our database is not asked about it. With `LEAFPEEK_AGREEMENT_EXISTING=yes` it is asked.
9. Before agreeing, an account with a report and a picture sees both on the page and can delete the picture. `/feedback` and `/feedback/picture` answer 403 and save nothing.

**Declining**

10. An account made after `SINCE`, without a row and without feedback, is deleted by one press. No row of it is left in any table, neither ours nor Supabase's, but the note of a broken-off sign-in that the privacy text names. The sign-in page shows `deleted_not_here`.
11. One press without the tick deletes nothing, and the page asks for the tick, for each of these: an account made before `SINCE`; one made after `SINCE` that has sent a report, as between `SINCE` and the new version; one that agreed to an older number and is asked again. With the tick, each is deleted.
12. The press in a tab left open after agreeing in another deletes nothing and leads to the interface.
13. Each outcome in the two tables above leads where its row says: nobody signed in, another account, no answer from Supabase, no answer from the database. Where a row says that nothing is stored or deleted, nothing is.
14. Both new addresses answer 403 to a request with another origin or none, and change nothing.

**Tabs that are open**

15. A page that was drawn before existing accounts were asked, and then sends a report, keeps the words, says why it was not sent, and leads to `/` at the press of "Go there". `/` shows the reason. The same for a picture.

**The switch**

16. Without `SINCE`, and on a copy also with it, `/`, the four addresses under `/feedback` and the sign-in page do what they do today, but for the titles. The new addresses change nothing, the table stays empty, and `/` asks our database nothing.
17. The app does not start with a time that is none, with another word than `yes`, or with `EXISTING` without `SINCE`.
18. `npm run site -- deploy` stops, with the domain where it was: for a `since` in the future; for number 0 with the agreement on; for a row older than `since`; and for a new version whose sign-in page does not say what the switch does. With the agreement off and rows in the table it prints a "NOTE:".
19. The version before works with the migrated database, and a row written meanwhile still counts afterwards.

**The texts and the record**

20. A test fails when a word, a link or the box of a numbered text changes under the same number, and does not when only the contact or the page's look does. Another fails when `STILL_COUNTS` is above the current number.
21. `npm run site -- agreements <account number>` prints what "How the operator shows a record" says, for an account with two rows and for one with none.
22. The sign-in page with the agreement on shows the two sentences above, before the button, with links to both texts.
23. No page, file for programs or message says "Terms of use" or "privacy notice" any more.
24. `test/database/kept.test.ts` and `test/database/attack.test.ts` name the new table and addresses, and `test/database/supabase-postgres.test.ts` finds row-level security on it.

**When something is away**

25. With the database away, `/` shows the page for that, and `/feedback` and `/feedback/picture` answer 503. An account that is not to be asked still gets the interface.

**Using the page**

26. With the keyboard alone one reaches and uses everything, in the order in which it stands, and sees where one is.
27. In the browser's accessibility tree each box has its whole sentence as its name, and the reason for coming again is an alert. The page has one main heading.
28. In a window 320 pixels wide nothing is cut off or has to be moved sideways, and both buttons are the same size. By hand: once on a real phone.

## Risks

- **The site now needs our database for `/`,** for accounts that are to be asked. Until now that page asked Supabase's sign-in alone. At the official site both are one project, so they are mostly away together.
- **One more question for each page and each report that is sent.** It is one row by its key.
- **Accounts that never answer pile up.** They hold a Discord id and names and serve nothing.
- **A box can be ticked without reading.** What the box about reading and the one about age are worth is the lawyer's to say.
- **People under 16** are told to press "No". Nobody can see whether they do.
- **Somebody can change a text and its checksum in one commit.** The test makes that a decision, and no accident. Reviewers have to look for it.

## Questions for the owner

1. **Are existing accounts asked too?** Recommended: yes, some days after this version is online. It is built, and off. Without it, those players have accepted nothing, and the terms do not bind them (section 1.2 of the draft).
2. **Box or sentence for the privacy policy?** For the lawyer. Until they answer: the box.
