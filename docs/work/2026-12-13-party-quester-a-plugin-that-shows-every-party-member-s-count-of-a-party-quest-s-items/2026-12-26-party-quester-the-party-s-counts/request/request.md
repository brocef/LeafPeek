# Party Quester, part B: the party's counts

## What and why

Each member's count of the stage's items, and the total, on every member's screen. It needs a way for the members' LeafPeeks to reach each other, which LeafPeek does not have. This page compares the ways; the owner chooses.

## Product changes

- **New:** a player joins their party's count, and sees each member's number with its age.
- **Changed, with way 1:** what the site and `docs/privacy.md` promise. Today nothing that is read is sent, except with a problem report.

## The ways

| | What the player does | What others learn | Cost | What it touches |
|---|---|---|---|---|
| **1. The official site** | One opens a party on leafpeek.app and tells the others its code. All are signed in and share their game there. | Members: a name, a count, its age. The site: that too, and who was in a party with whom. | No new service. Asking every 5 seconds, four players make about 2,160 requests in 45 minutes; to be measured against the free plans. | The privacy notice must change first. The draft terms allow what the site's own pages do, but no other program: so `leafpeek run` cannot take part. |
| **2. One member's LeafPeek** | One opens a port of their router, or all join one private network. The others type the address. | The host's internet address. Today's page also shows level, EXP, HP and MP, and lets every visitor change settings, with no password. | No money; much work to make it safe. | Design section 2 allows only addresses that the user typed. `browser-app --network` lets in home networks alone. |
| **3. A short text** | Each copies "Glowing Dust 12" from the card and pastes it into the party's chat. | What the player pastes. | Nothing. | No rule: LeafPeek neither types into the game nor reads its chat. The counts stand in the chat, with no total. |
| **4. Browser to browser** | As 1. | As 1, and each other's internet address. | As 1, or more: some home networks need a server in between. | As 1, and the site's rule that its pages contact no other place. |
| **5. The party's own Discord channel** | One makes a webhook, an address that programs can post to, and gives it to the others. | Everybody in that channel: names and counts. | Nothing. | Design section 2 allows it, since the user sets the address. Whoever has it can post there. Nothing shows on the game. |

## For every way with a connection

- **The name shown** is one that the player types for that party. The character's name is never sent by itself.
- **Who may join:** whoever has the code, up to six. The code is random, and ends with the party.
- **How long it is kept:** the newest count alone, with no history. It goes when the player leaves, and at the latest two hours after the last count.
- **A member without LeafPeek** types their number. It is marked as typed.
- **The total** adds only counts that are fresh. With an old or missing one it says "at least", and names whose is old.

## Recommendation

**Way 1, after part A has proved itself in play, and way 3 as a button on part A's card if the wait is long.** Way 1 asks the least of the players and needs no open port.

**It has a step before it:** the site reads the game in the browser, where part A gives no count yet, since a browser's pictures teach LeafPeek no item and a description names no slot there.

In Forgotten Hollow the leader hands in the dust. Once the others have given it to them, part A on the leader's screen is already the party's count.

## Questions for the owner

1. May the site pass a name and a count from one player to their party? It would be the first thing read from the game that it receives in play.
2. Is a name typed for the party right, or should it be the Discord name?
3. Is it enough that players take part through the site's page? Letting `leafpeek run` send counts too needs an exception in the terms.

## Out of scope

Chat, other players' screens, and any list of past parties.

## Constraints

- The terms and the privacy notice wait for the owner's specialist. Nothing of this goes online before.
- The rules of design section 2.

## References

- Part A, `Party Quester: the player's own count`: the count that is passed on.
- `docs/privacy.md` and the draft terms on the branch `site-terms`: what would have to change.
- `docs/displays.md`, "From another computer on the home network": what way 2 has today.
