# Web app: players share their market records with everyone, their guild, friends or a list

**A stretch goal** (the owner, 26 December 2026). It stays at the request stage for now.

## What and why

The official site can offer something that LeafPeek on one's own computer cannot: players see the market records that others have scanned. One player visits few shops; many players together see much more of the market. Each player chooses with whom they share.

## Product changes

- **Added:** a choice of who sees the player's market records:
  - everyone (fully public);
  - their guild;
  - their friends;
  - a list of players that they write themselves;
  - nobody.
- **Added:** people are named by their character's name and server in the game, not by their Discord name.
- **Added:** a player sees the market records that others share with them.

## Out of scope

- The profile that knows a player's guild and friends, and proving that a character belongs to a player. Both have items of their own (References).
- Any work beyond this request, until the owner takes it up.

## Constraints

- Sharing is the player's choice. With Privacy Mode or Privacy Mode Isolation, both planned, the records stay in the browser (the owner).
- The site's plan says that only the account's owner sees their records on the site. The privacy notice has to say otherwise before anything is shared, and it has to be settled what happens to records that were collected before that.
- Shop records hold the names of the shops' sellers and the shops' titles, which other players wrote.
- The spec of the server's item puts "Market prices shared between players" outside that item. This is the item for it.

**Questions of the owner's that the spec has to answer:**

1. How is junk or malicious data kept out, since what one player sends may be seen by others?
2. How are botters and other rule-breakers kept from scraping the market data that honest players upload?
3. How are people kept from using doctored pictures or game screens to see what is shared within a guild or among friends that they do not belong to?
4. What if two players who are friends, or in one guild, share differently? For example, player A shares with friends only and player B with everyone. What must LeafPeek mind with player B, so that player A's choice is respected?
5. How do changes in friends and guilds reach what is shared? (Keeping the profile up to date is the profile item's question.)

**Questions found while writing this, not answered yet:**

1. Does the choice hold for all of a player's records, or can it differ from server to server or shop to shop?
2. Does "friends" mean those on the player's own list, or only those who also have the player on theirs? And does somebody on the player's block list see public records?
3. Do others see single shop visits, or only market values worked out from them?

## Origin

The owner's request in the Windows session, 26 December 2026.

## References

- `2026-12-26-web-app-a-game-profile-that-the-player-may-set-up-on-first-use`: the profile from which the player's guild, friends and block list would be known. Sharing with everyone or with a written list does not need it, so it is no blocker.
- `2026-12-26-web-app-a-player-proves-a-character-is-theirs-by-whispering-a-code-in-the-game`: a proven name would answer much of question 3.
- `2026-12-06-stub-keep-the-market-analyzer-s-scans-on-the-public-server`: its comment of 15 December says that pooling scans needs its own consent and privacy design. That part is this item's now.
- `2026-12-23-the-market-analyzer-and-the-progression`: each shop visit becomes a record with an id of its own.
- `2026-12-23-web-app-privacy-mode-and-privacy-mode`: how a player keeps records in their browser.
- `2026-12-20-server-part-5-limits-the-record-of`: the server's limits on requests.

Blocked by `2026-12-23-web-app-history-is-kept-with-the`: the server holds no market records that could be shared until that item lands.
