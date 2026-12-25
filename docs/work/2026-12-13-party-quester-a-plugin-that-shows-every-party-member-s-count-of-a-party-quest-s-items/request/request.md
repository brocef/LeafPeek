# Party Quester: a plugin that shows every party member's count of a party quest's items

A new plugin, "Party Quester", for party quests. Several stages ask the party to collect a number of items from monsters, and
today the party has to talk to each other to know whether they have enough. With every member running LeafPeek, each one's
LeafPeek reads how many of the stage's items that player holds (from the inventory), and the plugin shows every member's
count, and the total, to the whole party.

The first two party quests (the owner's description, checked against guides by a researcher, 2026-12-13):

- **Kerning City Party Quest (KPQ)**, 4 players, level 21+, 30 minutes. Stage 1: each of the 3 members who are not the party
  leader asks the NPC Cloto for a clue; its answer is the number of "Coupon" that member must collect (10, 15, 21, 25 or 30),
  dropped by Ligators. Each trades exactly that many coupons to Cloto for one "Pass" and drops it to the leader, who turns in
  3 to advance. Coupon and Pass are untradeable party quest items in the Etc tab. The game shows the count only as the answer
  to Cloto's question, never as a number on screen. (The last stage also asks the leader for 10 items; guides disagree on
  whether coupons or passes.)
- **Forgotten Hollow Party Quest (FHPQ)**, Classic World only, 3-4 players, level 41+, 45 minutes. Stage 4, the map
  "Hidden Street : The Dimlit Path": the party collects "Glowing Dust" (a "Party Quest Item", Etc tab) from Rotten Mushrooms
  (1 each) and Myewoods (2 each), and a flower (5 or 7; guides disagree); the leader turns in 50 to Zelya to open the boss
  portal.

The plugin may grow other features later; this is the one to start with.

*Assumption (from the owner's description):* every member runs LeafPeek. How their LeafPeeks reach each other is for the
spec: design section 2 lets LeafPeek send data only to addresses the user or the hosting application configures, and the
design so far serves one player per core (design.md 112-119, 1447-1449; docs/displays.md).

## Origin

The owner's request in chat, 2026-12-13. No blocker (the owner, 2026-12-13): it does not wait for the LeafPeek server.

## References

- The owner's captures of FHPQ stage 4, in the data folder (whole frames, kept out of the repository):
  `recordings/capture-20261213-174125`, `capture-20261213-174133`, `capture-20261213-174140`. They show the map name with the
  minimap maximised and minimised, Glowing Dust and its description ("Party Quest Item"), the Etc tab, the "Time Left" timer,
  the stage's "CLEAR" banner, and the party list at the bottom right (members, HP bars, the leader's star).
- Guides: https://meowdb.com/msclassic/guides/kerning-city-party-quest-kpq-guide,
  https://meowdb.com/msclassic/guides/forgotten-hollow-party-quest-fhpq-guide,
  https://www.u4n.com/news/maplestory-classic-world-kerning-city-party-quest-guide-stage-answers-puzzles-and-bonus-runs.html,
  https://www.u4n.com/news/forgotten-hollow-pq-guide-for-maplestory-classic-world.html; items: https://meowdb.com/msclassic/item-db/429
  (Coupon), https://meowdb.com/msclassic/item-db/430 (Pass).
- leafpeek.work/2026-12-04-read-the-items-counts-and-prices-in-the-inventory-and-in-shops (completed) — the inventory counts it
  reads.
- leafpeek.work/2026-12-06-read-the-map-name-from-the-minimap-checked-against-a-table-of-the-game-s-maps (completed) — how it
  knows which stage the party is on.
- leafpeek.work/2026-12-06-name-every-inventory-item-by-its-picture-using-osms-data-explorer-s-item-icons — until it lands,
  Coupon, Pass and Glowing Dust are named only once LeafPeek has learned their pictures in play.
- leafpeek.work/2026-12-03-read-more-of-the-game-s-screen-shops-minimap-inventory-item-details-chat-and-gain-messages/2026-12-06-read-the-party-size-from-the-party-list
  — the party list (size, leader).
- leafpeek.work/2026-12-05-a-server-package-that-serves-leafpeek-to-many-users-through-their-browser-s-screen-sharing and its
  child for the rest of the server — a possible route between players, not a blocker.
- leafpeek.work/2026-12-05-a-server-package-that-serves-leafpeek-to-many-users-through-their-browser-s-screen-sharing/2026-12-08-plugin-architecture-one-contract-beside-the-core-or-in-the-server-s-sandbox-plugin-ui-as-data-and-the
  — the shape a new plugin takes.
- leafpeek.work/2026-12-13-a-test-that-sorts-every-reading-s-value-names-into-the-player-s-own-or-withheld-so-a-new-reader-must-choose
  and design open question 14 — sending players' names and counts to party members is a privacy question.

## Added 2026-12-24: slots that something covers

How a covered slot may be shown from memory, and when it no longer holds, is settled in `spec/inventory-and-npc-shop.md` of the item `2026-12-23-plugins-keep-showing-what-was-read-before-while-something-covers-it-…`. **The first of two items that is built takes those rules into a helper for all plugins:** this one, or `2026-12-08-market-analyzer-overlay-the-market-value-of-the-inventory-item-under-the-mouse-…`. Here a covered count is shown with its age, and is not added to the party's total as if it were new.
