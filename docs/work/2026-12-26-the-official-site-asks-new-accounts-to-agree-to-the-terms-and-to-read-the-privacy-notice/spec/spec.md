# Spec: new accounts agree to the terms and read the privacy notice

Paths are in `official-web-app/`.

## Capability changes

- **New:** `official-web-app/agreement`, agreeing to the terms before I use the site, or declining.
- **Changed:** `sign-in` (what follows the first one), `privacy-notice` (names what is newly kept), `terms-of-use` (who agrees, and when).

## Problem

- A sign-in ends with cookies and leads straight to `/` (`shared/sign-in.ts`, `finishSignIn`). There the player gets the whole interface (`app/(player)/page.tsx`).
- The account exists at Supabase from the moment Discord sends the player back. We cannot ask before that: until then nobody knows whether the account is new.
- Nothing of ours records that a player accepted anything. The tables are listed in `test/database/kept.test.ts`.

## Goals

- A new account agrees before it gets anything of the player's site, and the server enforces that.
- Declining is one press.
- What was accepted, and when, can be shown for as long as the account exists.
- The whole can be merged and stay off until the texts are approved.

## Non-goals

- No check of anybody's age beyond the box, and no parent's agreement.
- No record of the internet address or the browser that agreed.
- No message to players about small changes of a text. The drafts promise a word on the site when the privacy policy changes in something that matters: asking again covers that.
- No copy of the site asks anything.

## Design

### Who is asked

A signed-in account is asked when all of these hold:

1. The site is the official one.
2. The agreement is switched on (below).
3. The account was made after that day, or existing accounts are asked too.
4. It has not accepted a version of each text that still counts.

Supabase names the day on which an account was made each time we ask who is signed in, so existing accounts need no entry of their own.

### Three values

| Value | Where | Today | What it does |
|---|---|---|---|
| `LEAFPEEK_AGREEMENT_SINCE` | a setting, handed over by `npm run site -- deploy` from one line in `scripts/site/` | not set | A time. Accounts made from then on are asked. Not set: nobody is |
| `LEAFPEEK_AGREEMENT_EXISTING` | the same | not set | `yes`: accounts from before are asked too |
| `STILL_COUNTS` | `shared/agreement.ts` | terms 1, privacy 1 | The oldest version of each text that still counts. Raising one asks everybody who accepted only an older one |

- **The first two are settings** so that tests can switch them on in a finished build. The owner types nothing at Vercel: the command hands them over as it does `LEAFPEEK_VERSION` today.
- **The command stops when the time lies in the future,** since accounts made until then would slip through.
- **Raising `STILL_COUNTS` is a decision of the owner's,** and never follows from a changed text by itself.

### The versions

Each official text has a number and a day at the top of its file (`app/terms/official.tsx`, `app/privacy/official.tsx`). The number is what is stored. It goes up when the text changes in something that matters. A test fails when `STILL_COUNTS` is above the number of the text.

### The page

It is drawn at `/`, in the place of the interface, as one card. It needs no script.

- Two boxes, both unticked: "I am at least 16 years old, and I agree to the Terms of Service." and "I have read the Privacy Policy." Each text is linked and opens in a new tab.
- **"Continue"** sends both boxes and the versions that the page showed to `POST /agreement`. The server looks at both boxes itself. When one is missing, the page comes again and says which.
- **"No, delete my account"** stands beside it, as large. `POST /agreement/decline` deletes the account with the deletion that exists (`deleteAccount`), clears the cookies, and leads to the sign-in page, which says that the account is deleted.
- **"Sign out"** is there too, for whoever wants to decide later.

**Somebody who has an account already** (asked by the switch, or because a new version counts) sees the box of the changed text alone when it is a new version. They may have reports to lose, so "No" does not delete at one press: they can sign out, or tick "Delete my account and all that I sent" and press the button beside it.

**Pressing twice, or in two tabs.** `/agreement/decline` deletes at one press only while the account has accepted nothing. In a tab that was left open after agreeing in another, the button leads to `/` and deletes nothing.

### What is refused until then

| Address | Until the agreement is stored |
|---|---|
| `/` | shows the page above, and nothing of the player's interface |
| `/feedback`, `/feedback/mine`, `/feedback/picture`, `/feedback/picture/delete` | 403. All four go through `fromPlayer` (`app/feedback/answer.ts`), so the check stands there once |
| `/news` | open: it says whose sign-in the cookie is and which version is online, and nothing else |
| `/sign-out`, `/sign-out/everywhere`, `/delete-account`, `/sign-in…`, `/terms`, `/privacy`, `/licences`, `/health`, `/robots.txt`, `/llms.txt` | open |
| `/reader/…` | open, as today for everybody without a sign-in. Vercel gives these files out, and no program of ours is asked |

When our database does not answer, nobody can say whether the account has agreed. Then `/` shows the page that is shown today while Supabase is away, and the four addresses answer 503.

### What is stored

A new migration, `0007-agreements.sql`, makes two tables. Both point to `players`, which points to the account at Supabase, so each row goes when the account does (as in `0004-feedback.sql`).

| Table | Columns | When it is written | When it goes |
|---|---|---|---|
| `agreements` | `account`, `terms` (number), `privacy` (number), `agreed_at` | At "Continue". One row for each pair of versions; the first time counts | With the account |
| `unanswered` | `account`, `asked_since` | When a new account comes back from Discord, or at the latest when it first gets the page | At "Continue", or with the account |

- **Nothing else:** no internet address, no browser, no text of the box.
- **An older agreement stays** beside a newer one, since the terms say that a change does not count for what happened before it.
- **An existing account never gets a row in `unanswered`.** So it can never be deleted for not answering.
- **The player's row in `players`** is made with either.

### Accounts without an answer

**Proposal: they are deleted after 7 days,** by the hourly call of `/health` that deletes old pictures (`app/health/route.ts`).

- It takes at most 20 at a time whose `asked_since` is more than 7 days ago. Right before each deletion it looks once more that the row is still there. The work is done after the answer, so `/health` does not wait for Supabase.
- `/health` is open to anybody, and nobody can make it delete an account before its day.
- **What it costs:** one more question to the database an hour, and one to Supabase for each account. A deletion without anybody's press is new, and a fault in it would delete accounts. That is why it knows only `unanswered`, and tests show that no other account can be reached.
- **Who comes back on day 8** signs in again and gets a new account. They had no data on the site. What an earlier account left in their browser is not touched, since it belongs to their Discord id.
- **One gap of seconds stays:** whoever agrees at the very moment of the deletion has to sign in and agree again.
- **What the privacy text can promise:** "after 7 days, and at most 8, while the site runs".

### What the pages say

- **The sign-in page:** "The first time, we ask you to agree to our terms of use." It replaces today's line about the terms once the agreement is on. No page says that signing in is agreeing.
- **`/terms`:** the approved text says that one accepts by ticking the box.
- **The privacy notice** gets one row: "Which version of the terms and of this notice you accepted, and when", to be able to show it, until the account is deleted; and one sentence on accounts without an answer. The rest stays.

### A copy that somebody else runs

It asks nothing and stores nothing: its rules are its runner's, and we do not know them. The tables are there and stay empty. Its `/terms` says already that whoever runs it sets the rules.

### Another way that was weighed

The versions could stand in the account's own data at Supabase (`app_metadata`), which a player cannot change. That needs no migration and no question to our database at each page. But that data goes into every pass and cookie, holds one state and no history, and cannot tell the hourly job which accounts never answered. So: tables.

## Acceptance criteria

Those from 1 to 9 are shown on a build with the official address and the agreement on, 10 and 11 as they say.

1. After a first sign-in, `/` holds both boxes, unticked, and nothing of the interface. The four addresses under `/feedback` answer 403.
2. With both boxes, `POST /agreement` stores one row with both numbers and the time, removes the row in `unanswered`, and leads to `/` with the interface.
3. With one box or none it stores nothing, and the page says which is missing.
4. "No, delete my account" leaves no row of the account in any table, neither ours nor Supabase's, but the note of a broken-off sign-in that the privacy notice names. The sign-in page says that the account is deleted.
5. The same press after an agreement in another tab deletes nothing.
6. Everything above works in a browser with JavaScript switched off.
7. An account made before `LEAFPEEK_AGREEMENT_SINCE` gets the interface. With `LEAFPEEK_AGREEMENT_EXISTING=yes` it is asked, and one press on "No" does not delete it.
8. An account that accepted version 0 of a text is asked again for that one alone, and keeps its older row.
9. `/health` deletes an unanswered account that is 7 days old, and none that is younger, that has agreed, or that is an existing one.
10. Without `LEAFPEEK_AGREEMENT_SINCE`, and on a copy also with it, everything is as before, and both tables stay empty.
11. `test/database/kept.test.ts` and `test/database/attack.test.ts` name the new tables and addresses. The version before works with the migrated database.

## Risks

- **The site now needs our database for `/`.** Until now that page asked Supabase's sign-in alone. At the official site both are one project, so they are mostly away together.
- **One more question for each page and each request of feedback.** It is one row by its key.
- **A box can be ticked without reading.** Whether a box is the right form for the privacy notice, and what the box about age is worth, is the specialist's to say. The page can lose either without a change of the design, since only the versions are stored.
- **People under 16** get no way in but a box that they tick wrongly.

## Questions for the owner

1. Are existing accounts asked too? Built, and off. Without it, those players have accepted nothing, and section 1.2 of the draft terms does not bind them.
2. Is 7 days right for accounts without an answer?
3. The titles: the drafts say "Terms of Service" and "Privacy Policy", the pages today "Terms of use" and "Privacy". One pair should count everywhere. This spec takes the drafts' in the boxes.
