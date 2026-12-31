# Market Analyzer: a planner says the cheapest way to scroll any piece of equipment to the stats you want

## What and why

The Market Analyzer can say what a piece that lies in a shop would cost to make. It cannot answer the question before that: "I want this item with these stats. What is the cheapest way to get it?"

There are many ways to the same stats, and some are much cheaper than others. A player can use safe scrolls that add little, or risky ones that add more, and change between them after each success or failure. Nobody works that out by hand.

The owner asked for an answer to this for any item, as a feature of the Market Analyzer.

## Product changes

New, on the Market Analyzer's page. The player names a piece of equipment that takes scrolls and the stats they want, and sees:

- **Which scroll to use next,** in every situation on the way, and when to give the piece up and start with a new clean one.
- **What it costs on average,** and what an unlucky player pays: 9 of 10 pay no more than this.
- **What is used up on average:** clean pieces, and scrolls of each kind.
- **What a point more or less would cost.**
- **Which pieces for sale are a better start,** or have the wanted stats already. That includes pieces that are scrolled in part and have slots left.

It works for every piece of equipment that scrolls exist for.

Nothing is removed. What stands beside a shop's rows and beside an item's description stays as it is.

## Out of scope

- Prices from other websites.
- What a finished piece would sell for, as advice to trade.

## Constraints

- **It comes after the plugin's move.** The Market Analyzer is being moved from Rust to TypeScript, and a plugin gets no new features during its move.
- **Prices come from the shops that the player opened, and from what the player types.** Nothing is fetched from any website. Some prices will be missing, so the planner has to be of use without them all.
- **The owner asked for the request and the spec only.** Plan and code wait for their word.

## Origin

Asked by the owner on 31 December 2026, in chat.

## References

- `2026-12-14-market-analyzer-prices-a-scrolled-item-against-the-cost-of-scrolling-a-clean-one-in-the-overlay-and-as-a` — built the cost to make a piece, for the piece under the mouse and as a command. It works out the whole plan inside, and tells only the average cost and the first scroll. This item is the rest.
- `2026-12-23-market-analyzer-the-cost-to-make-a-piece-starts-from-the-price-of-pieces-known-to-be-clean-and-average` — makes the price of a clean piece better. The planner takes the same price, so it gains from it, and need not wait for it.
- `2026-12-19-market-analyzer-record-the-price-of-a-piece-of-equipment-only-after-its-stats-and-upgrade-slots-were-read` — built the hover that keeps the stats of pieces for sale, on which the last point above rests.
- `2026-12-14-market-analyzer-records-a-hovered-listing-s-stats-with-the-scan-so-clean-and-scrolled-listings-can-be-told` — asked for the same earlier. What it asks for beyond that is not needed here.
- `2026-12-21-market-analyzer-shows-two-values-for-scrolled-or-uneven-equipment-one-for-its-stats-one-for-a-clean-average` — related: values of scrolled pieces.
- `2026-12-26-web-app-players-share-their-market-records-with-everyone-their-guild-friends-or-a-list` — related: more shops on record mean fewer missing prices.
- `leafpeek.work/2026-12-31-a-plugin-s-page-is-there-without-a-shared-game-in-the-library-and-on-the-official-site` — without it the planner can be used only once a game was shared. It blocks nothing; criterion 32 of the spec waits for it.

Blocked by `2026-12-29-the-market-analyzer-is-written-with-the-plugin-kit`: the reason stands under Constraints.
