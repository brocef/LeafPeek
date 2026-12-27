# Party Quester, part B: the party's counts

## What and why

Each member's count of the stage's items, and the total, on every member's screen. Today the party has to ask each other whether they have enough.

The owner's answers of 2026-12-26, which replace the page of options that stood here:

- It "likely requires running in the prod web app rather than locally (no serverless peer-to-peer)": a direction, through the official site.
- A first version that shows only the own count is not enough: "No, should show all player counts".
- Both quests: "Do both".
- Party members see "Player name, item count".

## Product changes

- **New:** on the official site, a player makes a party or joins one by its code, and sees each member's name and count, and the total, also on the game.
- **Changed:** what the site and `docs/privacy.md` promise. Today nothing that is read leaves the browser, except with a problem report.

## Out of scope

Level, HP, map or anything else of a member. Chat. A list of past parties. Taking part without the site.

## Constraints

- The site's free plans, and at most $50 a month.
- The new terms and privacy text wait for the owner's specialist. Nothing of this goes online before the text that names it.
- LeafPeek gives the game no input: whoever wants to say the code in the party's chat types it.
- No new pictures of the quests for a while.

## References

- Part A, `2026-12-26-party-quester-the-player-s-own-count`: the count that is passed on.
- `official-web-app/docs/design.md`: how the site asks, keeps and deletes.
- `2026-12-26-the-official-site-asks-new-accounts-to-agree-to-the-terms-and-to-read-the-privacy-notice` (branch `site-terms`): an account that has not agreed can send nothing.

## Added 2026-12-26: decided after the reviews

- **At the limit of the free plans parties are turned away.** No paid plan now. Vercel Pro, $20 a month, is the later way.
- **The character's name,** as LeafPeek reads it, is shown before joining, and the player can change it.
- **Whoever made a party can close joining,** since the code stands in public chat.
