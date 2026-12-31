# A plugin's page is there without a shared game, in the library and on the official site

## What and why

What the plugins gathered can be looked at only while a game is shared, or was shared since the page was opened. A player who comes back in the evening, with the game closed, sees on every plugin's page: "Here you see a plugin's own page, while a game is shared."

So a player with the game closed cannot, today:

- look at their sessions in the Progression Tracker;
- look up a price in the Market Analyzer;
- plan how to scroll a piece of equipment, once the planner is there. That is done best before one plays.

The data is there: on the official site it is kept in the player's browser between visits. Only the page does not show it.

## Product changes

- A player opens a plugin's page without sharing a game, and sees what the plugin has kept. They can use it: search, choose, type.
- The page still says that no game is shared, and offers to share it.
- It holds for the library's pages, so for every app that is built with them, and for the official site.

## Out of scope

- Values of the game that were read earlier, such as the level or HP. They are of the moment.
- Data on another computer or in another browser.

## Constraints

**The rule on the official site was made on purpose** (22 December 2026): no page draws the game or a plugin before the player presses Start. Until then the site checks whether the game is read well, and no plugin runs. This request changes that rule for the time in which nothing is shared. What Start means while a share is being checked has to stay clear.

**The owner's yes to this is still missing.** The question is in their list. Nothing past the request is done before their answer.

**What is asked of each plugin** without a picture is for the spec. Some can say little then, such as the Debugger.

## Where it is decided in the code

Read on 31 December 2026, at commit `f7e8cdb90`. It was not tried in a browser.

- **The library's page:** `web/library/src/pages/App.tsx:94` shows `NotShared.tsx` in the place of every page while the connection says `not_shared`.
- **The library's reader:** `web/library/src/reader/reader.ts:400` says `not_shared` and gives no view until a share was handed over. After a share has ended it goes on giving one, as long as the page is open.
- **The official site:** `official-web-app/app/(player)/sharing.ts` makes a reader only for a share, and says `not_shared` until Start.
- **What is no obstacle:** without a picture the reader takes a step each second (`web/library/src/reader/reading.ts:365`), and each step sends every running plugin a state (`rust/host/src/plugins/running.rs:637`), in answer to which it draws.

## Origin

Found while the spec of the scrolling planner was reviewed, on 31 December 2026 (its section 13). Asked for by the session that leads the work.

## References

- `leafpeek.work/2026-12-06-market-analyzer-a-plugin-that-records-what-player-run-shops-sell-and-at-what-price/2026-12-31-market-analyzer-a-planner-says-the-cheapest-way-to-scroll-any-piece-of-equipment-to-the-stats-you-want` — the planner. Its first step can be built without this, so nothing is blocked; its criterion 32 can be met only after this.
- `leafpeek.work/2026-12-05-a-server-package-that-serves-leafpeek-to-many-users-through-their-browser-s-screen-sharing/2026-12-05-the-rest-of-the-leafpeek-server-once-the-owner-chooses-how-pictures-are-taken/2026-12-20-server-part-4-sharing-the-game-on-the` — its spec, section 2, holds the rule about Start.
- `leafpeek.work/2026-12-05-a-server-package-that-serves-leafpeek-to-many-users-through-their-browser-s-screen-sharing/2026-12-05-the-rest-of-the-leafpeek-server-once-the-owner-chooses-how-pictures-are-taken/2026-12-22-the-official-web-app-shows-leafpeek-s` — gave the library the state `not_shared` and its page.
- `docs/design.md`, "An app in which a game first has to be shared" — the decision, which this would change.
- The capabilities `official-web-app/plugin-pages` and `official-web-app/kept-between-visits` — what a player has today.
