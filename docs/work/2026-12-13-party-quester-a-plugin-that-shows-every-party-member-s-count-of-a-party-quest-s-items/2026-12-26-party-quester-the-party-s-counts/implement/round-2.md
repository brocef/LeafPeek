# Implement, round 2

It answers the two code reviews of round 1. Same branch and worktree. Not merged, and not online. No finding was refused.

## The player's side

1. **A used-up budget of the site** is told only after a press, or to who is in a party. "OK" puts it away.
2. **On the game the party stands first,** then the total and the page's note, then what the player is asked to do. Names in the total are cut as in the table. In Kerning City the player's own part can stand behind "N more".
3. **Each "Stop sharing" on LeafPeek's page leaves,** also before Start. If the page never heard of a party, it says nothing when that fails.
4. **A code that nobody has:** with nobody else in the party the page says to make a new one, else to ask the others.
5. **A 403 in a party is told.** After 15 minutes without a word to the site the page says itself that the player is out.
6. **Dust that is handed over:** one line on the card, while two members have some. The two tables of Kerning City leave no room for it, so there it stays on the page.
7. **The browser's own button:** the Privacy Policy says that it does not leave.

## The server's side

1. **The operator's texts** give the SQL Editor's user the app's rights and take them away at the end. A text to open the feature again is new; the old advice lost the number of the day. All ran on Supabase's Postgres image as `postgres`.
2. **The privacy texts** were gone through sentence by sentence. The player's page now says when it is drawn whether there is a party, so "Leave" is offered right after a reload. That is one question more to our database for each load of the page.
3. **Cleaning is committed before the work,** and locks the party before its silent members.
4. **The counting question** has the request's time limit in Postgres too, and so has the connection.
5. **`/health` tells of new reports** also when one of its two deletions failed.
6. **What counts as a request** is said as it is.

"Leave" of an account that has still to agree leaves no row any more (criterion 15). New tests: names, code and numbers in the logs while the database fails (19), and signing out while the database refuses (7).

## Tests

- Root: `npm test`, 1,227 and 14 passed. Nothing under `web/` changed, so `build:app` was not needed.
- `official-web-app/`: `npm test`, 1,080 passed, and the type check. `npm run test:full`: 127, 621 and 156 passed.
- Python, the six named files: 268 passed. `check-rules` and `tcw validate`: no findings.
- **Seen to fail with the code of round 1:** 5 tests of the server, 9 of the page's state, and those of the card.
- Not run: the whole Python suite, Windows, `npm run test:container`. Not tried: the game, and Supabase's real SQL Editor.

## Known, and left

- **"Stop sharing" in a tab that waits to take LeafPeek over from another one** does not leave the party: the other tab goes on with LeafPeek, and with the party. The last review found this, against what stood here.
- **After the last review,** the question of a page that is being drawn ("is this account in a party?") ends in Postgres with the page's 1.5 seconds too, by the same way as a party's requests, with a test.
- Leaving a party in the very moment in which it is cleaned away, after its 90 minutes, could still end in a 503. Nothing is damaged by it.
