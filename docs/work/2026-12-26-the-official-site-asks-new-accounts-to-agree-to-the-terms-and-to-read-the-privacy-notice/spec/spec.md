# Spec: new accounts agree to the terms and read the privacy policy

Paths are in `official-web-app/`, line numbers those of commit 43921eb1. Cut to a first version on 2026-12-26: "Later" names what went out.

## Capability changes

- **New:** `official-web-app/agreement`, agreeing to the terms before I use the site, or declining.
- **Changed:** `sign-in`, `privacy-notice`, `terms-of-use`, `delete-my-data` (a second place to delete the account), `feedback` (nothing can be sent before agreeing), `profile` (titles of two links).

## Problem

A sign-in leads straight to the whole interface (`shared/sign-in.ts:164`, `app/(player)/page.tsx:17`), and nothing records that a player accepted anything. We cannot ask earlier: only when the account exists do we know that it is new.

## Goals

- A new account agrees before it gets anything of the player's site, and the server enforces that.
- Nobody loses reports by one press.
- What was agreed to, and when, can be shown while the account exists.
- It can be merged and stay off until the texts are approved.

## Non-goals

- What "Later" names.
- A check of anybody's age beyond the box, or a parent's agreement.
- Deleting accounts by a clock. One without an answer stays, can use nothing, and is asked at its next visit.
- Asking anything on a copy that somebody else runs.

## Design

### Who is asked

The setting `LEAFPEEK_AGREEMENT_SINCE` holds a time, such as `2027-01-10T18:00:00Z`. An account is asked when, looked at in this order:

1. the site is the official one, and the setting is there;
2. the account was made at that time or later (Supabase's `created_at`);
3. it has no row in `agreements`. Only this needs our database.

- **The default is new accounts only.** To ask existing accounts too, `SINCE` is set to a time before the first account.
- **A wrong time stops the app at its start,** as every wrong setting does.
- **An account made between `SINCE` and the new version's going online** is asked at its next visit. If it has sent a report by then, "Declining" protects that.

### The page

It is drawn at `/` in the place of the interface, as one card, and needs no script:

1. The heading "Before you go on", and the reason if a refusal led here.
2. A box, unticked: "I am at least 16 years old, and I agree to the Terms of Service." Below it: "If you are under 16, press "No, delete my account"."
3. A box, unticked: "I have read the Privacy Policy."
4. "Continue", and as large, in a form of its own, "No, delete my account".
5. "Sign out", and "Your account number is …", which the privacy policy asks for in letters to us.

Each text is linked and opens in a new tab.

**An account that has sent something** also sees an unticked box above "No, delete my account": "Delete my account and all that I sent. This cannot be undone." Beside it stands whom to write to instead.

### Declining

One rule, looked at when the button is pressed. It deletes with `deleteAccount` (`shared/sign-in.ts:263`), and is looked at inside that function: after it knows whose account it is, and before it deletes.

- **With a row in `agreements`,** the account is never deleted by this button, ticked or not. The profile has "Delete my account".
- **Without a row, and with nothing in `feedback`,** one press deletes it.
- **Without a row, and with something in `feedback`,** the box must be ticked.

### What the two buttons lead to

`POST /agreement` gets the boxes, the number of each text that the page showed, and the account number. `POST /agreement/decline` gets the tick and the account number. Both check origin and account as `/delete-account` does (`app/delete-account/route.ts`). The first row that fits counts.

| What happened | "Continue" | "No, delete my account" |
|---|---|---|
| Another origin, or none | 403 | 403 |
| An earlier press deleted the account | the sign-in page | the sign-in page with `deleted_not_here` |
| Nobody is signed in | the sign-in page | the sign-in page: "You were signed out before, so this press deleted nothing." |
| Another account is signed in here | `/` of that one | `/` of that one |
| Nobody can say who is signed in, since Supabase is away | `/`: "We do not know whether your answer was saved. Try again in a minute." | `/`: "This press deleted nothing. Try again in a minute." |
| Our database does not answer | `/`: "We do not know whether your answer was saved. Try again in a minute." | `/`: "Your account was not deleted, because LeafPeek is not answering. Try again in a minute." |
| The account has a row, or is not to be asked | `/` | `/` |
| A box is missing | the page, which says which one | the page: "Tick the box first if you want to delete your account and all that you sent." |
| A number is not the current one | the page: "The text has changed since you opened this page. Please look at it again." | – |
| None of these | stores one row; `/`, the interface | deletes; the sign-in page with `deleted_not_here` |
| The account vanishes just before the row is stored: the pointer to `players` refuses | the sign-in page | – |
| Supabase does not answer the deletion itself | – | `/`: "We do not know whether your account is deleted. Try again in a minute." |

- **Only "None of these" stores or deletes.** Those that say "do not know" may have.
- **"No" looks for an earlier deletion before it asks our database** (`shared/sign-in.ts:274`). Else "was not deleted" could be false. For the same reason it says no more than "This press deleted nothing" while Supabase is away.
- **"We do not know whether your account is deleted" goes along to the sign-in page.** If the account is gone, `/` leads there (`app/player.ts:12`), and the sentence would be lost.
- **`deleted_not_here`** (`shared/problems.ts`) becomes: "Your account is deleted. If LeafPeek kept something in this browser, it is still here: a button in our Privacy Policy deletes it."

### What else is refused until there is a row

- **`/feedback` and `/feedback/picture`** answer 403 and save nothing. An open page then says that no answer came, and keeps the words. The check stands once, in `fromPlayer` (`app/feedback/answer.ts:13`).
- **All else is as today,** `/feedback/mine` and `/feedback/picture/delete` too.
- **When our database does not answer** for an account that is to be asked, `/` shows today's page for "Supabase is away", and the two that send answer 503.

### The numbers of the texts

**A number stands for exact words.** Today's placeholders are number 0: they may change freely, and nobody can be asked to agree to them. The lawyer's texts are number 1.

- **Each text from 1 on has a file of its own** (`app/terms/versions/1.tsx`, `app/privacy/versions/1.tsx`), which stays when a newer one follows. It shares no words with a copy's page, as `app/privacy/shared.tsx` does today.
- **`shared/agreement.ts` has an entry for each:** number, the exact words of its box, checksum. A test works out each checksum again.
- **Until a number is online with the agreement on, its words may change.** Afterwards never: other words need another number.

**The checksum** is SHA-256 over lines in UTF-8, with one line break between them: the number, the words of the box, and then the text as drawn, from its title and day to its end.

- **Blocks:** each heading, paragraph, entry of a list and cell of a table is one line, in the page's order. Empty ones go.
- **Whitespace:** each run of spaces, line breaks and non-breaking spaces is one space, with none at a line's ends.
- **Links:** the words, then the address in `<` and `>`.
- **Numbers of sections and letters such as "(a)"** are written as words in the text, so they count.
- **Not counted:** bold, whether something is a list or a table, and the list of contents.
- **Fixed words stand for** whom to write to, which the repository never holds (`docs/design.md:341`), and for the button of `app/privacy/DataHere.tsx`.

**Tests bring their own texts,** since the numbers are 0 at the merge. The functions behind both addresses, and the deploy command, take the entries as an argument. Tests of a finished build read the numbers from the page's form. The app itself allows 0.

### What is stored

The migration `0007-agreements.sql` makes one table. It points to `players`, so each row goes with the account (as in `0004-feedback.sql`).

- **Its columns:** `account`; `terms`, the number that the player agreed to; `privacy`, the number that they ticked to have read, which is no consent; `agreed_at`, when "Continue" was pressed.
- **The key is account, terms and privacy together,** so that "Later" needs no other table. This version writes one row for each account.
- **Row-level security is on, with no policy and no grant,** as for every table.
- **The row in `players`** is made with it if there is none.

**To show a record,** `docs/official-site.md` gets a query for Supabase's SQL Editor, with the right to read the table if the Editor's user lacks it.

### Bringing it online

`scripts/site/agreement.ts` holds `SINCE`, a time or nothing. `npm run site -- deploy` hands it over as it does `LEAFPEEK_VERSION` (`scripts/site/deploy.ts:95`). The sentence about agreeing on `/sign-in` carries the time in its HTML, so the command can ask any version for it.

- **Before anything is sent,** it stops when `SINCE` is in the future, when a text's current number is 0 although `SINCE` is there, and when `SINCE` is later than the time that https://leafpeek.app names now. Else accounts would slip through.
- **Only an answer 200 without the time means that the site names none.** Anything else is "could not be asked".
- **It prints a "NOTE:"** when the site names a time and the new version has none, and when the site could not be asked.
- **Before the domain moves, and after it,** it stops when `/sign-in` does not name exactly `SINCE`, or names a time although there is none.
- **Its checks of `/privacy` and `/terms`** look for words that the approved texts lack (`scripts/site/ask.ts:55`, `:57`). Now they look for two marks in the HTML: the text's number, which a copy has not, and one on the link to whom to write to.

`docs/official-site.md` says:

- **Never move `SINCE` to a later time.** While the agreement is off, or after going back, the command has nothing to compare with: take the last time from Git's history.
- **Bring versions online with the command alone.**
- **Going back to a version before this one** asks nobody, and the database goes on working. Go forward again soon: the older privacy text does not name the rows. Accounts made meanwhile are then asked.
- **"Later" must be built before the first change of a text that matters,** since any row lets an account in.

### What the pages say

**The sign-in page,** while the agreement is on, in the place of today's sentence about the terms (`app/sign-in/page.tsx:33`), with links to both texts:

> If you have no account here yet, this button makes one as soon as Discord sends you back: from then on we keep who you are at Discord, and when and from which internet address you signed in, as our Privacy Policy says. Before you can use it, we ask you to agree to our Terms of Service.

**The titles are "Terms of Service" and "Privacy Policy" everywhere** from the merge on, also on a copy.

**Today's privacy text** gets what is newly kept, and that an account without an answer stays. Both are worded "once we ask you to agree", so that they are true while the agreement is off.

## Acceptance criteria

"On" means: the official address, `SINCE` in the past, and an account made after it. Each has an automatic test.

1. On, after a first sign-in, `/` holds all that "The page" lists, both boxes unticked, and nothing of the interface.
2. "Continue" with both boxes stores one row with the numbers that the page showed and the time. Sent twice, there is one row, with the first time.
3. Every other cell of the table of outcomes leads where it says, and changes nothing where it says so. A lower and a higher number than the current one are both tried.
4. An account without a row and without feedback is deleted by one press. No row of it is left but the note of a broken-off sign-in, which the privacy text names.
5. One without a row that has sent a report is deleted only with the tick: made after `SINCE`, and also an old one with `SINCE` before it.
6. One with a row is not deleted by `POST /agreement/decline`, ticked or not.
7. Before agreeing, the two addresses that send answer 403 and save nothing. `/feedback/mine` and `/feedback/picture/delete` work.
8. With our database away, an account made before `SINCE` gets the interface. One that is to be asked gets the page for that, and 503 from the two that send.
9. Without `SINCE`, and on a copy also with it, all is as today but for the titles, the sentence `deleted_not_here` and what is new in the privacy text, and both new addresses change nothing. With a wrong time the app does not start.
10. `npm run site -- deploy` stops in each case under "Bringing it online", before the domain moves where it says so, and prints each "NOTE:". `/privacy` passes with the drafts' words about whom to write to, and not without the link.
11. On a made-up text, the checksum changes with a letter, a link's address, a section's number, the box, or a paragraph cut in two, and not with spaces, bold, or whom to write to. A wrong checksum in an entry fails a test.
12. The version before works with the migrated database, and the rows still count afterwards.
13. The new table has row-level security. The documented query, run as the SQL Editor's user on Supabase's Postgres (`test/database/supabase-postgres.test.ts`), shows a row.
14. On, the sign-in page shows the sentences above before the button. No page, message or file for programs says "Terms of use" or "privacy notice".
15. Agreeing and declining work without JavaScript and with the keyboard alone. Each box has its sentence as its name, a reason is an alert, and at a width of 320 pixels nothing is cut off.

## Risks

- **`/` now needs our database** for accounts that are to be asked. That is one project with Supabase's sign-in.
- **Accounts that never answer pile up,** and a box can be ticked without reading, or by somebody under 16.
- **Whoever agrees in one tab while another is just deleting** loses the account.
- **Somebody can change a text and its checksum in one commit.** Reviewers have to look for it.

## Later

The work item `2026-12-26-the-official-site-asks-everybody-again-after-a-change-of-its-terms-or-privacy-policy-that-matters`: asking again, what open tabs say, the card "What you sent", a command that prints a record.

## Questions

1. **For the owner: are existing accounts asked too?** Recommended: yes, some days after this version is online.
2. **For the lawyer: a box "I have read the Privacy Policy", or a sentence with the link?** The box is built; the sentence if they say so.
