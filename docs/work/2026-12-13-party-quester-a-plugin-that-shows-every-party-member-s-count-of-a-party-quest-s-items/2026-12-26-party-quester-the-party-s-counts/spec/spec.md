# Spec: Party Quester, the party's counts

Revised on 2026-12-26 after three reviews, and corrected while building ("What building changed"). Paths beginning with `app/`, `shared/` or `docs/design.md` "of the site" are in `official-web-app/`. It rests on part A, and players get both together.

## Capability changes

- **New:** `official-web-app/party`: make a party, join one by its code, leave it.
- **Changed:** `plugins/party-quester` (the members and the total on its card), `apps/reader-in-browser` (a page can hand a plugin something to show), `official-web-app/privacy-notice` and `official-web-app/delete-my-data`.
- **Taxonomy, new:** the term Quest party.

## Problem

Each member knows only their own count. The site has no way from one player to another: nothing that is read reaches the server but with a problem report (`docs/design.md` of the site, "What it may do"), and no player sees anything of another (`app/privacy/official.tsx`, "Where, and who can see it").

## Goals

1. Up to 4 players see each other's name and count, on the game and on the page, and the total of Glowing Dust and of Passes.
2. Nobody who was not told the code gets in.
3. Nothing is sent before the player presses a button that says what is sent.
4. A party ends after 90 minutes at the latest, and nothing of it is shown from then on.
5. It stops at a fixed budget, and the rest of the site goes on.

## Non-goals

- Anything of a member but name, count, the count's age, and whether it can be more.
- **A total of the Coupons, and how many are needed.** Each member needs a different number of Coupons, so a total says nothing.
- Taking part from `leafpeek run`. It shows the player's own count, and says on its page: `The party's counts are on leafpeek.app, which passes them between players.`
- Removing a member, or opening a closed party again. The others make a new one.
- A count of wrong codes, a limit on parties at a time, and a shortest time between requests: "Requests and cost" has limits that do their work.
- From browser to browser, or one member's LeafPeek that the others open: both show members' internet addresses to each other.

## Design

### Making and joining a party

1. **Make a party** is on Party Quester's page on the site. The site answers with a code, such as `K7QM-3XWD`: 8 characters out of 32, without those that look alike (0 and O, 1 and I).
2. The player tells it to the party, typing it into the game's chat or elsewhere.
3. **The others type it** on the same page and press **Join**.

**Both forms say first,** above the button: `Your party sees this name and how many of the quest's items you hold, until you leave or the party ends.`

- **The name** is a field. It holds the character's name as LeafPeek reads it, and the player can change it. Nothing of it is sent before the press.
- **An account is in one party at a time.** Joining another leaves the first.
- **A party ends** when the last member leaves, and 90 minutes after it was made.
- **A member of whom nothing was heard for 15 minutes is out,** and can join again.
- **Whoever made it can close joining,** with a button. The code then opens nothing any more, also for somebody who was in before. If the maker leaves first, joining stays as it is.

**How a stranger is kept out:** there are 32 to the power of 8 codes, about a million million. If the whole budget of requests below went into guessing, with 100 parties going on, the chance to hit one would be about 1 in 70,000.

- A wrong code, an ended party and a closed one get the same answer. A full party says that it is full.
- **Whoever has the code can come in** until joining is closed, also a stranger who reads it in the public chat. All see the members' names, so a stranger is seen.

### What is sent, and when

While the player is in a party and the page reads the game, the page asks every 15 seconds. **Outside the stages with items it asks once a minute,** which is enough to stay in the party (part A's `asked` is then empty; while no map reads it is null, and the page asks every 15 seconds). One request does both: it brings the own counts, and takes back the party's. So a new number is seen within about 30 seconds.

| Sent by the page | For |
|---|---|
| for each of the three items, the number, how many seconds ago, whether it was read or typed, and the mark `at_least`; or "none" | the others |
| the sign-in's cookie, and the account's number that the page shows, as with a report | to know whose it is |

- **"None" deletes the number on the server.** Each request names all three items, and what it says replaces what was there. So a number is gone for the others when part A has none, as after leaving the quest's maps.
- **The mark `at_least`** is part A's: on that player's own card stands "Another item looks the same", so they may hold more. The others see `at least 12`, and the total says `at least` too. Without it a short number would look certain to them.
- **Handing over settles this way.** Ben gives his 12 to Ann. His place is empty, so A has no number any more, and the others see `no number yet`. Ben presses **I have none,** and they see 0. A reads the 0 by itself only where the whole tab is in sight and LeafPeek knows every item in it, which is rare on the site: it knows the pictures of about 40 of the 435 Etc items, and a browser learns none. A leader without Coupons presses it too.
- **The answer** holds each member's name, those same numbers with their age and mark, whether joining is open, and when the party ends.
- **The code** goes to the server at joining alone, in the request's body.
- **Not sent:** level, HP, map, the world, the inventory's other items, how many are needed, any picture.
- **Leave,** a button always in sight, deletes the member's row at once. Signing out and "Stop sharing" leave too: the first on the server, since the page is gone by then, the second by a request of the page.
- **A share that ends by itself,** as when the game is closed, does not leave. The page asks no more, and after 15 minutes the member is out.
- **The time for asking** comes from the reader's looks at the game, since a browser slows the clock of a tab behind the game. To be tried in Chrome.
- **It lies in the page's memory alone.** A page loaded anew asks once, at Start, whether the account is in a party, and sends no number with that. It gets the party but not its code, and says so. Before that it knows from the site, which drew it, whether there is a party, and offers to leave it.

### From the page to the card and back

- **From the plugin to the page:** Party Quester's `data`, which the page already gets with each view, as part A's section "What part B gets" says: for each item the number, its age in seconds, `read` or `typed`, and `at_least`.
- **From the page to the plugin:** the library gets one general thing, `reader.hand(plugin, data)`, which the plugin gets with `@plugin.on_handed`. A page that runs LeafPeek's reader can hand a plugin a small piece of data to show (at most 4,000 bytes). The page hands over the party, with ages in seconds, and the plugin draws the card, also on the overlay. Nothing in the library names the site.
- **What is handed over lies in memory alone.** Neither the library nor the plugin writes it into a log, a setting, a session or a file, and it goes with no problem report.

### What the site keeps

Tables like the others: closed to Supabase's web access, and a deleted account takes its rows along.

| Table | Holds | Deleted |
|---|---|---|
| parties | the code, when it was made, whether joining is open | when the party has ended |
| members | party, account, name, whether they made it, the newest numbers with their times, "read" or "typed" and `at_least`, and when the account last asked | on leaving, after 15 silent minutes, and with the party |
| requests of an account | account, day, how many | after the day is over, within about an hour |
| requests of the site | day, how many: numbers alone | after 30 days |

- **What has ended counts as gone at once.** Its rows are deleted at the next making or joining of any party, and by `/health`, which is asked every hour.
- **The clean-up of parties does not hang on that of pictures:** `/health` does each by itself, so that one that fails leaves the other done.
- **Promised is only this:** nobody sees anything of a party after 90 minutes, and it is deleted within about an hour after that, or when the site runs again if it stood still, as with pictures.

### What others send can be false

- **A name** has 1 to 20 characters. Line breaks, unseen characters and those that turn the direction of writing are taken out. It is shown as plain text.
- **A number** is whole, from 0 to 9,999. An item is one of the three.
- **A false count cannot be found out.** The page says `as each player's LeafPeek says`.

### What the player sees

On the page stands one table with a column for each item. On the card, in the stage's maps, each item that the stage asks for has a table of its own, with the total below it and names cut after 12 letters:

| Member | Glowing Dust |
|---|---|
| Ann | at least 12 |
| Ben | 9, 2 min ago |
| Cem | 0 |
| Dan | 4, typed 30 s ago |
| **Total** | **at least 25, not all of it new** |

- **The total stands plain** only when each member has a number that is at most 60 seconds old and none has the mark `at_least`. Else it says `not all of it new`, `at least`, or who has no number.
- **Dust that is handed over can count twice** until both have looked at their inventory again.
- **Kerning City:** the same for Coupon and for Pass. Only the Passes have a total.
- **Party Quester is on at first** from this part on. Nothing more is read for it, since the Progression Tracker needs the same windows.
- **Whoever plays with the game at its normal size** gets no card from a browser: neither map nor inventory reads there (`docs/compatibility.md:244`). The status bar does, so they can share and join. They see the party on the page, and type their numbers for all three items. The page says why, in the words that are there (`NORMAL_SIZE`, `sharing-words.ts:122`).

| When | The page says, and the card in short |
|---|---|
| Wrong code, party ended or closed | `No party can be joined with this code. Check it, or ask for a new one` |
| Full | `This party is full: it has 4 players` |
| The party is over | `This party is over. Make a new one for the next run` |
| Left, or joined another party, on another page | `You are not in this party any more: you left it, or joined another one, on another page` |
| Out after 15 minutes | `You were taken out, since your page was silent for 15 minutes. Join again with the code, or ask for a new party` |
| The share ended by itself | `Your party gets no new numbers. Share again within 15 minutes, or you are taken out` |
| Requests stay without an answer for 45 seconds | `The party does not answer`, and the numbers go on getting older |
| 429, the account's day is used up, also after a reload | `You have used up party sharing for today. Your own count goes on. Try again after midnight, UTC` |
| 429, the site's budget is used up | `Party sharing has used up what this free site can give in 30 days. Your own count goes on. It can take days until there is room again` |

After a 429 the page asks no more until the player presses a button.

**Why not "tomorrow" for the site:** its budget counts the last 30 days. A day gives back only what was used 30 days before, which can be nothing.

### Who may take part

An account that is asked to agree to the terms and has not done so gets 403 from each of these addresses but "Leave", by the same check as the reports (`app/feedback/answer.ts`). The page then says why.

**Privacy Mode** is planned and not built: nothing that plugins read will go to the server. With it on, Make and Join will be off, with that reason. Whichever is built second adds this.

### Requests and cost

**What counts at Vercel.** The free plan gives, for 30 days, 1 million runs, 4 hours of computing and 360 GB-hours of memory. Memory counts at 2 GB for as long as a run lasts, waiting for the database included: 180 hours of runs in all. Past a limit the whole site can be paused until the owner acts.

`proxy.ts` counts as a run too, so **one request of the page is probably 2 runs** (inferred, not stated by Vercel).

**The budget: 150,000 requests in 30 days.** A party of 4 that asks every 15 seconds makes 720 in 45 minutes. That gives 208 such parties, 7 a day.

| Part of the free plan | Rest of the site, a guess | The budget | Together |
|---|---|---|---|
| Runs | 50,000 (5 %) | 300,000 (30 %) | 35 % |
| Computing, at a guess of 10 ms a run | 0.1 hours (3 %) | 0.8 hours (21 %) | 24 % |
| Memory, at a guess of 1 second a request | 14 GB-hours (4 %) | 83 GB-hours (23 %) | 27 % |
| The same when each request takes 1.5 seconds | 21 GB-hours (6 %) | 125 GB-hours (35 %) | 41 % |

- **The rest of the site** is guessed from 20 players with a page open for 3 hours a day, which asks every 5 minutes.
- **A request of a party gives up after 1.5 seconds** and answers 503, since the 10 seconds that other pages wait would use up the memory when the database is slow. The renewal of a sign-in in `proxy.ts`, once an hour, has the same limit there.
- **Requests are counted, not parties:** each one of a signed-in account to these addresses, refused ones too, by the day. Only the 403 of an account that has to agree first is not counted, and leaves no row. The sum of 30 days counts.
- **Many at the same moment:** one statement of the database both checks the limit and adds one, for the account and for the site, and what it added stays when the request is then refused. When the site has none left, the account's own count still goes up. Reading first and adding later would let all of them through.
- **Joining locks the party's row first,** and only then counts its members. Else two who join at the same moment could both become the 4th.
- **From 135,000 on no new party is made,** so that those going on can end. At 150,000 every address of the feature but "Leave" answers 429. No other address of the site looks at the budget.
- **An account has 1,000 requests a day,** which is 4 hours in a party. So one account can use at most 20 % of the budget, also by making and leaving. What it sends beyond that is refused and not counted, else it could close the feature for all.
- **Not stopped by this:** a program that goes on asking after a 429, as at any other address. Vercel's firewall and closing the account are for that.
- **After a failure the page waits longer:** 15 seconds, 30, then 60. Supabase renews 150 sign-ins in 5 minutes for one internet address. If renewing is broken, four members behind one address try about 28 times.
- **Measured before it opens:** what the site uses in 30 days, and what 1,000 requests of parties cost, in Vercel's own figures. If both together take more than half of any allowance, the budget is lowered.

**Supabase Realtime, where pages listen, would carry more.** Pages would send changes only. At 60 changes of each player a party is 960 messages (one to 3 others counts as 4), so the free 2 million carry about 2,000 parties, and Vercel's million is not touched. It is not taken: the page would need a key of Supabase's and a connection that stays open, against the decision of 2026-12-23, and our server could not check names and numbers before others get them. **It is the way to look at again if the budget proves too small.**

Sources, read on 2026-12-26: [Vercel's Hobby plan](https://vercel.com/docs/plans/hobby), [its functions' pricing](https://vercel.com/docs/functions/usage-and-pricing), [Routing Middleware](https://vercel.com/docs/routing-middleware), [Supabase's plans](https://supabase.com/docs/guides/platform/billing-on-supabase), [Realtime's limits](https://supabase.com/docs/guides/realtime/limits), [how its messages count](https://supabase.com/docs/guides/platform/manage-your-usage/realtime-messages).

### Sentences that become untrue

| Where | Today | Becomes |
|---|---|---|
| `app/privacy/shared.tsx`, `NOTHING_SENT` | "Nothing that is read from it is sent either, unless you report a problem." | also: unless you join a party; then the name you chose and how many of the quest's items you hold |
| `app/privacy/official.tsx`, "What we keep about your account" | – | two new rows. Name, numbers and times: to show them to your party; until you leave, or about an hour after the party ended (90 minutes at most), with the exception for a site that stands still. How often you asked today: to share the site fairly; until about an hour after the day is over |
| the notice for copies (`app/privacy/Copy.tsx`), "For your account it keeps" | | the same two |
| `app/(player)/sharing-words.ts:7`, and `test/browser/share.test.ts:24` | "The site gets nothing of what is read, unless you report a problem." | or join a party |
| the repository's `README.md:18` and `:20`, and the site's `README.md:17` | nothing that is read is sent, but with a problem; what the site keeps | also what a party gets |
| `app/privacy/official.tsx`, "Where, and who can see it" | "No other player can." | but for your party, which sees the name and the numbers |
| `app/privacy/official.tsx`, "Logs": "every few minutes" | | every 15 seconds while you are in a party |
| `docs/design.md:24` of the site, "It receives no picture of the game, and nothing of what is read" | | names the party beside the report |
| the repository's `docs/privacy.md`: "In short", the table's row "Who can see it", "Nothing that is read is sent", "With the overlay on the game", "What the site keeps", "See for yourself" | | the same facts; the overlay also gets the members' names |
| the repository's `docs/design.md`, 12.5 | – | a line on what a page can hand a plugin |

What changes in the drafts for the owner's specialist is listed outside the repository.

## What building changed

- **The names of files** are those of today, after `site-terms` was merged.
- **On the game each item has a table of its own,** and totals are lines below it: in a table with two columns of numbers the overlay cut the numbers.
- **A 403 is not counted.** Counting it would leave a row of an account that has agreed to nothing (criterion 15).
- **The renewal of a sign-in has 1.5 seconds too.** With 15 it could use up the memory that the limit is there to save. One that is cut off is made up for by the next request.
- **The code is not told again** after the page is loaded anew. Whoever joined has typed it, and still has it.
- **A sentence was missing** for whoever left on another page.
- **Party Quester is on at first,** since it was off only until the party's counts came.

**After the first review (round 2):**

- **On the game the party stands first,** and what the player is asked to do below it: a card shows 14 lines, and in Kerning City the total could stand behind "N more". The card of the dust says that it can count twice.
- **"Stop sharing" on LeafPeek's page always leaves,** also before Start. The browser's own button does not, and the Privacy Policy says so.
- **That the site's budget is used up** is told after a press, or to who is in a party, and can be put away.
- **Not counted** are also requests that are refused before they are looked at (409, 413, 415), and "Leave" of an account that has still to agree.
- **A page that has not reached the site for 15 minutes says itself that the player is out.**

## Acceptance criteria

Each has an automatic test. "In a party" means an account that made or joined one.

1. Before "Make a party" or "Join" is pressed, no request of the page holds a name or a number that was read. The field shows the name before.
2. The body of the request holds only what "What is sent" lists.
3. Two accounts in one party see each other's name and numbers after at most two requests each. A third account that is in none, or in another, gets nothing of them from any address.
4. A wrong code, an ended party and a closed one give the same answer. A 5th member is told that the party is full.
5. Joining a second party deletes the row in the first. Only the maker can close joining, and then the code lets nobody in, also somebody who was in before.
6. **Handing over:** Ben's 12 becomes 0 when his page sends 0. When it sends "none", his number is gone from the table and from every answer, and the total says that he has none. Leaving the quest's maps does the same. A typed number shows as typed to the others.
7. After Leave, signing out, "Stop sharing" or deleting the account, no row of the account is in `members`. When the last member goes, the party's row is gone.
8. 90 minutes after it was made, a party answers as an ended one, also before anything was deleted. After the next making, joining or `/health` no row of it is left. The same holds for a member silent for 15 minutes.
9. A name of 21 characters is refused, and so is one of which nothing is left after the cleaning. One with HTML, a link or characters that turn the direction of writing shows as plain text on the page and the card.
10. A negative number, 10,000, a fraction, a fourth item and any unknown field are refused, or left out and not stored.
11. The total is plain only when each member's number is at most 60 seconds old and without the mark `at_least`. With one of 61 seconds, with a mark, or none, the card says so, and that member's own line says `at least`. Coupons have no total.
12. With 135,000 requests in 30 days, making is refused, and asking goes on. With 150,000, all but Leave gives 429, and the page, `/news`, signing in and a report work as before. A day that is more than 30 days old no longer counts.
13. A refused request of an account counts, up to its 1,000th of the day. The 1,001st gives 429 and changes no count. Making and leaving 500 times uses up that account's day and nobody else's.
14. With a database that does not answer, a party's request ends with 503 after 1.5 seconds, and the page asks after 15, 30, 60 and 60 seconds. After a 429 it sends nothing more by itself. Loading it anew twice within a second gives no 429.
15. An account that has to agree first and has not gets 403 and leaves no row. Leave works for it.
16. Each line of the table of sentences appears in its case, the share that ends by itself included.
17. With no map read, the page shows the party and three fields, and the game shows no card.
18. The library's files name neither the site nor its addresses (the test exists), and a plugin that is handed more than 4,000 bytes gets nothing.
19. A member's name, the code and a number stand in no line that the site logs, also when the database fails, and in no log, saved file, setting or problem report of the page, the reader or the overlay.
20. `leafpeek run` shows the own count and the sentence under "Non-goals", and sends nothing.
21. **At the same moment:** with one request left, for the account or for the site, 20 requests sent together let one through. With three members in a party, two who join together make four, and the other reads that it is full.
22. `/health` deletes what has ended, also when deleting pictures fails. An account's row of yesterday is gone after it.
23. "I have none" gives the others a 0 marked as typed.
24. Where `asked` is empty the page asks once a minute, and the member stays in the party.
25. Each sentence in "Sentences that become untrue" is changed in the same version. The tests of the notice (`test/database/kept.test.ts`) know the new tables.

## Risks

- **Nothing of it was tried in the game.** Part A's guesses hold here as well.
- **A character's name reaches the site for the first time.** It is on no report today.
- **The budget is small:** 7 parties a day. Time outside the stages with items costs a quarter of that inside.

## For the owner

**Decided on 2026-12-26:** parties are turned away at the limit, and nothing is paid for now (Vercel Pro, $20 a month, is the later way). The character's name goes to the party, shown before joining and changeable.

**Asked, not answered yet:** the pictures of Coupon and Pass (part A).
