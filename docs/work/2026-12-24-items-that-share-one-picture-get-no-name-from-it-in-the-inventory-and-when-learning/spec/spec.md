# Spec: a picture that several items share gives no name

## What was counted (2026-12-24)

From the hashes in the file list that `leafpeek tables icons` fetches (commit c1c5beef, 5,386 items; no icon was downloaded):

- **124 pictures** belong to items with different names. Within one tab of the inventory:

| Tab | Shared pictures | Names |
|---|---|---|
| Equip | 7 | 14 |
| Use | 18 | 268, most of them scrolls |
| Etc | 19 | 65 |
| Cash | 6 | 13 |
| Decoration | 25 | 57 |

- **Of the 105 pictures that come with LeafPeek, four are shared in one tab:** Torn Ledger Pages (ten Etc items), Apple (Roger's Apple), Safety Charm and Megaphone (an exchange coupon each).
- **Three more belong to an item of another tab too,** which was then called by the wrong tab's name: Unagi (Etc: Rina's Unagi Special), White Potion (Etc: Fresh Milk), Mithril Maul (Etc: two hammers).

## Decisions

1. **The list of shared pictures** comes from the same command and goes into the same file, `shared-icons.json`, under `pictures`: for each picture that items of different names have, their IDs. Hashes of files only, nothing from pixels.
2. **A name from a picture** counts in the open tab only when no other item that goes in that tab has the same picture. So in the Etc tab, where Rina's Unagi Special goes, the picture does not say Unagi. This holds for shipped and learned pictures, in the game's own pictures and a browser's, and under a cooldown. While the tab is not known, every tab counts. In the equipment tab, items of the Cash Shop do not count: they are in the decoration tab.
3. **A name the tables lack** is used as before.
4. **A description under the mouse says which one it is.** The slot under the mouse gets the description's name while the description shows, when the description shows that slot's picture and says the same in two pictures in a row (the description can be one picture behind the mouse). Nothing is remembered of it afterwards: another item with the same picture could come to lie there.
5. **A description or a shop's row that contradicts a shipped name** takes that name away on this computer, as long as the two names still contradict each other: `seen.json` gets the picture's fingerprint with `"shared": true`, the other name, and no picture. Only a whole name that the tables have can do it, since a letter can be misread (review of 24 December). For learned pictures this was so already. It is not done for two items that the list knows to share the picture, since rule 2 already tells them apart by tab.

A shop's own text names its rows as before. Nothing changes there.

## What a player sees

These slots have no name any more until the mouse is on them: Torn Ledger Pages, Apple, Safety Charm, Megaphone. Their counts are not given either, since a count belongs to a name.

**Learned names go too, and one of them is common:** Aquamarine has the picture of Sparkling Rock, an Etc item with the ID of a quest item. So do Fairy Dust, Garnier, War Bow and Long Sword have another item's. The rule makes no difference between an item that a player has often and one that nearly nobody has: the tables do not say how rare an item is. Whether some should be excepted is a question for the owner.

## Limits

- Two icon files that differ and look the same are not in the list. Only their pixels could tell, and that waits for the owner's decision. A contradiction (5) finds such a pair.
- From a browser, a description names no slot (4) and takes no name away (5): nothing is learned there. `leafpeek browser-app` does follow what `leafpeek run` took away on the same computer.

## Acceptance

| | |
|---|---|
| 1 | The command writes each picture that items of different names have, with their IDs, and says what changed |
| 2 | A shipped picture that another item of the open tab shares gives no name; the same picture in a tab where one item has it does |
| 3 | A learned picture likewise, also under a cooldown and in a browser's picture |
| 4 | A picture that only an item of another tab was known by gives no name in the tab of the item that shares it |
| 5 | The description names the slot under the mouse, in its second picture, and no other slot; after it, the slot has no name |
| 6 | A description or a shop's row with another name takes a shipped name away, at once and after a restart, also in `browser-app`; one with the same name does not |
| 7 | Without the list, or with a damaged one, names are given as before |
