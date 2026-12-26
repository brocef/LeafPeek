# Spec: Party Quester, the party's counts

Written on 2026-12-26. Paths beginning with `app/`, `shared/` or `docs/design.md` "of the site" are in `official-web-app/`. It rests on part A, and players get both together.

## Capability changes

- **New:** `official-web-app/party`: make a party, join one by its code, leave it.
- **Changed:** `plugins/party-quester` (the members and the total on its card), `apps/reader-in-browser` (a page can hand a plugin something to show), `official-web-app/privacy-notice` and `official-web-app/delete-my-data`.
- **Taxonomy, new:** the term Quest party.

## Problem

Each member knows only their own count. The site has no way from one player to another:

- **Nothing that is read reaches the server,** but with a problem report (`docs/design.md` of the site, "What it may do").
- **No player sees anything of another** (`app/privacy/Notice.tsx:96`).
- **Nothing stays open between a page and the server.** The owner decided on 2026-12-23 that a page asks, and gets an answer.

## Goals

1. Up to 4 players see each other's name and count, and the total, on the game and on the page.
2. Nobody who was not told the code gets in.
3. Nothing is sent before the player presses a button that says what is sent.
4. Everything is gone when the party ends, and 4 hours after it was made at the latest.
5. It stays within the free plans, and cannot use up what the rest of the site needs.

## Non-goals

- Anything of a member but name, count and the count's age.
- Taking part from `leafpeek run`. It shows the player's own count, and says: `The party's counts are on leafpeek.app, which passes them between players.`
- Removing a member. Whoever wants to be rid of one leaves with the others and makes a new party.
- **Ways not taken:**
  - One member's LeafPeek that the others open: it shows the host's internet address, and today's page would let each of them change its settings.
  - From browser to browser: some home networks need a server in between, and members would learn each other's internet address.
  - A text that players copy into the chat: no total, and it gets old at once.

## Design

### Making and joining a party

1. **Make a party** is on Party Quester's page on the site. The site answers with a code, such as `K7QM-3XWD`: 8 characters out of 32, without those that look alike (0 and O, 1 and I).
2. The player says it to the party, in the game's chat or elsewhere, and types it themselves.
3. **The others type it** on the same page and press **Join**.

**Both forms say first what is sent,** above the button: `Your party sees this name and how many of the quest's items you hold, until you leave or the party ends.`

- **The name** is a field. It holds the character's name if LeafPeek has read it, and the player can change it. Nothing of it is sent before the press.
- **An account is in one party at a time.** Joining another leaves the first.
- **It ends** when the last member leaves, and 3 hours after it was made. A member of whom nothing was heard for 15 minutes is taken out, and can join again.

**How a stranger is kept out:** there are 32 to the power of 8 codes, about a million million, and at most 20 parties at a time. With all of the month's million requests spent on guessing, the chance to hit one is about 1 in 50,000. A wrong code and a full or ended party get the same answer. After 10 wrong codes an account waits 10 minutes.

**Whoever has the code can come in,** also somebody to whom a member passed it on. All see the names of those in the party, so a stranger is seen.

### What is sent, and when

While the player is in a party and the page reads the game, the page asks every 10 seconds. One request does both: it brings the own counts, and takes back the party's.

| Sent by the page | For |
|---|---|
| for each of the three items with a number: the item, the number, and how many seconds ago it was read or typed | the others |
| the sign-in's cookie, as with every request | to know whose it is |

- **The answer** holds each member's name, those same numbers with their age, and when the party ends.
- **The code** goes to the server at joining alone, in the request's body. An address would stand in the logs.
- **Not sent:** level, HP, map, the world, the inventory's other items, any picture.
- **Leave** is a button, always in sight while in a party. It deletes the member's row at once. Signing out and "Stop sharing" leave too.
- **The time for asking** comes from the reader's looks at the game, not from the page's clock: a browser slows the clock of a tab behind the game. How well this holds is to be tried in Chrome.
- **It lies in the page's memory alone.** A page loaded anew asks once whether the account is in a party.

### What the site keeps

Two tables, made like the others: closed to Supabase's web access, and hanging on the player, so a deleted account takes its row along.

| Table | Holds |
|---|---|
| parties | the code, and when it was made |
| members | party, account, name, the newest numbers with their times, and when the account last asked |

- **The newest numbers replace the older ones.** There is no history.
- **An ended party counts as gone at once.** `/health`, which is asked every hour, deletes what has ended. So nothing is kept longer than 4 hours after a party was made, as long as the site runs.
- **One more row** holds how many parties were made in each of the last 30 days: numbers alone.

### What others send can be false

- **A name** has 1 to 20 characters. Line breaks, characters that cannot be seen and those that turn the direction of writing are taken out. It is shown as plain text, never as a link or a button.
- **A number** is whole, from 0 to 9,999. An item is one of the three. The server takes only that, whatever else arrives.
- **Nothing is done with it but showing it.** It goes into no record, price or session.
- **A false count cannot be found out.** The page says `as each player's LeafPeek says`.

### What the player sees

The library gets one general thing: a page that runs LeafPeek's reader can hand a plugin a small piece of data to show (at most 4,000 bytes). Party Quester shows the party that it is given. So the overlay shows it too, and nothing in the library names the site.

On the card, in the stage's maps:

| Member | Glowing Dust |
|---|---|
| Ann | 12 |
| Ben | 9, 2 min ago |
| Cem | no number yet |
| **Total** | **21, not all of it new** |

- **The total stands plain** only when each member has a number that is at most 60 seconds old. Else it says `not all of it new`, and who has no number.
- **Dust that is handed over can count twice** until both players have looked at their inventory again. That is why an old number is never added as if it were new.
- **Kerning City:** the same, with a column each for Coupon and Pass. Each member needs a number of coupons of their own, so there the total says little. It stands there because the owner asked for it.
- **When the site does not answer** for 30 seconds, the card says `The party does not answer`, and the numbers go on getting older.

### Who may take part

An account that is asked to agree to the terms and has not done so gets 403 from each of these addresses, by the same check as the reports (`app/feedback/answer.ts`, on the branch `site-terms`). The page then says why.

A copy of the site that somebody else runs has the same feature. Its own notice says who runs it.

### Requests and cost

One party: 4 players, 45 minutes, a request each every 10 seconds, so **1,080 requests**. 20 parties at once: **21,600** in 45 minutes, 8 a second.

| Way | What the free plan has a month | Parties a month | 20 at once |
|---|---|---|---|
| **Asking every 10 seconds** (chosen) | Vercel: 1 million requests | 925 | 2 % of the month |
| | Vercel: 4 hours of computing | 1,300, at a guess of 10 ms for a request | 2 % |
| Supabase Realtime, where pages listen | 2 million messages, 200 connections, 100 messages a second | 463, if each sends every 10 seconds: one message to 3 others counts as 4 | 80 connections, 32 messages a second |
| A connection held open at Vercel (WebSocket) | 360 GB-hours of memory, counted as long as it is open | not worked out | – |

- **Why not Realtime:** it is no cheaper, the page would need a key of Supabase's, and the page's policy would have to open for another address. Today only our server talks to Supabase.
- **Why not a WebSocket:** the owner took it out on 2026-12-23, and it needs memory all the time.
- **The free plan costs nothing and is not billed beyond its limits: the whole site is paused.** So the feature has limits of its own: 20 parties at a time, and 450 made in 30 days, which is at most 490,000 requests. Whoever comes later reads `Too many parties at the moment. Try again later.`
- **To be measured before it opens:** the computing time of one request, and whether Vercel counts the site's `proxy.ts` as a request of its own. If it does, 450 becomes 225.
- **The server refuses an account that asks more often than every 5 seconds.**

Sources, read on 2026-12-26: [Vercel's Hobby plan](https://vercel.com/docs/plans/hobby), [its functions' pricing](https://vercel.com/docs/functions/usage-and-pricing), [Supabase Realtime's limits](https://supabase.com/docs/guides/realtime/limits), [how its messages count](https://supabase.com/docs/guides/platform/manage-your-usage/realtime-messages). The 360 GB-hours come from an older copy of Vercel's page.

### Sentences that become untrue

| Where | Today | Becomes |
|---|---|---|
| `app/privacy/Notice.tsx:16`, `NOTHING_SENT` (on `site-terms`: `app/privacy/shared.tsx`) | "Nothing that is read from it is sent either, unless you report a problem." | also: unless you join a party; then the name you chose and how many of the quest's items you hold |
| the same notice, "What we keep about your account" | – | a new row: name, numbers and times; to show them to your party; until you leave, or 4 hours after the party was made |
| `Notice.tsx:96` | "No other player can." | but for your party, which sees the name and the numbers |
| the same notice, "Logs": "every few minutes" | | every 10 seconds while you are in a party |
| `docs/design.md:24` of the site, "It receives no picture of the game, and nothing of what is read" | | names the party beside the report |
| the repository's `docs/privacy.md`: "In short", the table's row "Who can see it", "Nothing that is read is sent", "What the site keeps", "See for yourself" | | the same facts |
| the repository's `docs/design.md`, section 2 | the site is "for its maker to say" | no change of a rule. A line in 12.5 on what a page can hand a plugin |

The drafts for the owner's specialist need the same. What changes in them is listed outside the repository.

## Acceptance criteria

Each has an automatic test. "In a party" means an account that made or joined one.

1. Before "Make a party" or "Join" is pressed, no request of the page holds a name or a number that was read.
2. The body of the request holds only what "What is sent" lists. A test compares its fields word for word.
3. Two accounts in one party see each other's name and numbers after at most two requests each. A third account that is in none, or in another, gets nothing of them from any address.
4. A wrong code, a full party and an ended one give the same answer. The 11th wrong code within 10 minutes gives 429, a right one too.
5. A 5th member is refused. Joining a second party deletes the row in the first.
6. After Leave, signing out, "Stop sharing" or deleting the account, no row of the account is in `members`. When the last member goes, the party's row is gone.
7. 3 hours after it was made, a party answers as an ended one, also before `/health` has run. After `/health` no row of it is left. A member who has not asked for 15 minutes is no longer in the answer.
8. A name of 21 characters is refused, and so is one of which nothing is left after the cleaning. A name with HTML, a link or characters that turn the direction of writing shows as plain text on the page and on the overlay's card.
9. A negative number, 10,000, a fraction, a fourth item and any unknown field are refused, or left out and not stored.
10. The total is plain only when each member's number is at most 60 seconds old. With one of 61 seconds, or none, the card says so.
11. The 21st party at a time and the 451st in 30 days are refused, and nothing else of the site is. An account that asks twice within 5 seconds gets 429.
12. An account that has to agree first and has not gets 403 and leaves no row.
13. The library's files name neither the site nor its addresses (the test exists), and a plugin that is handed more than 4,000 bytes gets nothing.
14. `leafpeek run` shows the own count and the sentence under "Non-goals", and sends nothing.
15. Each sentence in "Sentences that become untrue" is changed in the same version. The tests of the notice (`test/database/kept.test.ts`) know the new tables.
16. Neither code, name nor number stands in a line that the site logs, also when the database fails.

## Risks

- **Nothing of it was tried in the game.** Part A's guesses hold here as well, most of all for Kerning City. The player notices when a number is missing, and can type it.
- **A character's name reaches the site for the first time,** if the player leaves it in the field. It is on no report today.
- **A tab behind the game** may ask less often than every 10 seconds. The ages then say so.
- **The game at normal size** is not read from a browser, so those players type.
- **The site is paused if a limit is reached.** Half of the month's requests stay for the rest, which needs few.
- **Members see the name of somebody who joined by a passed-on code,** and that one sees theirs, until they leave.

## Questions for the owner

1. **May LeafPeek ship two small pictures, Coupon and Pass, made from OSMS's icons?** (part A) Recommended: yes. Without them the site cannot count these two, and players type.
2. **May the character's name go to the site and to the party,** for 4 hours at the most, filled in for the player to change? Recommended: yes, since party members are to see the player's name.
3. **Is it right to turn a party away when the site's own limits are reached,** and not to pay for more? Recommended: yes, until it is known how many play.
