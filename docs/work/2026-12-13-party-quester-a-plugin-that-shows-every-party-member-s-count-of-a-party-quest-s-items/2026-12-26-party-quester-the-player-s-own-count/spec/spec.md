# Spec: Party Quester, the player's own count

Written on 2026-12-26. What was measured, and what could not be, stands under "Problem". Paths of code are from the repository's top.

## Capability changes

- **New:** `plugins/party-quester`, the plugin.
- **Changed:** `reading/inventory`: an item whose picture several items share has its number and the names it can have.
- **Changed:** `reading/more-panels`: the full minimap's title on maps with Forgotten Hollow's icon.
- **Taxonomy, new:** the term Party quest, and the feature Party quest count.

## Problem

A player in a party quest has to open the inventory to know how many of the stage's items they hold. LeafPeek could say it, but three things are in the way.

### 1. Glowing Dust has no name and no number in the inventory

There are two causes, and each is enough alone:

- **Its picture is not known.** None of `leafpeek/tables/pictures.json` is Glowing Dust's, and none was learned on this Mac. A single stored picture teaches nothing: a description names a slot from the second picture in play on.
- **Its picture is shared.** Even a known one gives no name where another item of the same tab has it (`leafpeek/tables/icons.py:71`). The reader then returns a slot with neither name nor number (`leafpeek/builtin/inventory.py:114`). So "nothing covers it" is right: the item is in plain view, and could not be named.

With the mouse on the item, a description names the slot and its number is read (`leafpeek/engine/learning.py:177`). When the mouse leaves, both are gone.

| Item | Others in the Etc tab with its picture | What OSMS's data says of those |
|---|---|---|
| Glowing Dust (4001024) | Glowing Pollen (4031189), Fairy Dust (4031098) | Pollen: the quest "Light for the Road", from level 41, asks for 3. Fairy Dust: no quest asks for it |
| Coupon (4001001) | Ticket to Ellinia (Basic) (4031084) | A ticket for the ship |
| Pass (4001002) | Tickets to Construction Site B1, B2 and B3 (4031036 to 4031038) | Tickets for Kerning City's subway |

All of them are in the data of the classic client. Whether a player can get each one, the data does not say.

**So the map does not settle the name.** "Light for the Road" comes right before "The Road Home", Zelya's quest that sends the party down this very road. A player in the party quest can well carry Glowing Pollen. The subway starts in Kerning City too.

### 2. The map's name does not read with the minimap fully open

The Windows session reports that "The Dimlit Path" reads with the minimap minimized, and not with it fully open. All letters of the name are known in both sets of letters, so letters are not the cause.

The title is looked for beside the map's icon, whose right edge is the last column with 25 of 37 rows near black (`leafpeek/builtin/minimap.py:55` and `:369`).

- An earlier spec says that this icon has dark columns further right than others.
- **That is not confirmed.** In OSMS's copy of the icon the last such column is the same as in Kerning City's, but it has only 26 dark rows, one more than needed. Kerning City's has 36. How the game draws it has to be measured on the capture.
- **41 maps have this icon,** all of Forgotten Hollow's region. No picture of another one was found among those read, so the fault may be on all of them.

### 3. The number is in sight only while the Etc tab is open

- **Gains:** the game's message for an item reads "... x1 earned. (Etc)" (`leafpeek/builtin/gain_messages.py:25`), with the name in letters, so a shared picture does not matter. **Whether the game sends one for a party quest's item is not known.**
- **Losses:** LeafPeek knows no message for what was dropped, traded or handed in.

### What could not be measured

The three captures are on the Windows PC only, and no other picture of a party quest was found on this Mac. What is said of them here is the Windows session's report.

### What OSMS's data has

- **It has** the items with their descriptions and a mark for party quest items, the maps with their NPCs, and which monsters are on them: 22 Rotten Mushrooms and 8 Myewoods in The Dimlit Path, 22 Ligators in Kerning City's first stage.
- **It lacks** the party quests themselves: no stages, no numbers needed, and nothing of what a monster drops. So the 50 in the parent's request has no source that we may use yet.

## Goals

1. In The Dimlit Path the player sees how many Glowing Dust they hold, and how old that number is.
2. No number stands there that LeafPeek did not read from an item known to be Glowing Dust.
3. On every other map the plugin shows nothing on the game.

**Why Forgotten Hollow first:** it is the only one of the two quests with pictures. Kerning City's follows when `tasks/kerning-party-quest.yaml` has given some.

## Non-goals

- Other members' counts, a total for the party, or anything sent anywhere (part B).
- Kerning City's quest. Later the player chooses their number of coupons with a button (10, 15, 21, 25 or 30, which the pictures must confirm), since only the talk with Cloto tells it.
- Reading a talk with an NPC, the quest's clock or the party list.
- A browser's pictures, so also the official web app. No picture is learned there, and a description names no slot (`leafpeek/engine/learning.py:55`).
- **A helper for covered slots.** The request's section of 2026-12-24 gives it to the first of two items that is built. This plugin draws no slot, so it has nothing to take out into one. The helper falls to the item on market values beside the inventory. **This departs from the request; whoever accepts the spec accepts that too.**

## Design

### The reading: which items a slot can be

A slot with a known picture that several items of the tab share keeps `name` empty, as today. It gets two things more:

- **`could_be`:** the names that it can have, from `shared-icons.json`. Empty for every other slot.
- **`count`:** its number, read by the same rules as a named slot's.

This holds for pictures that come with LeafPeek and for learned ones. What uses slots today goes on as before, since such a slot still has no name.

### The plugin: a place that is confirmed

- **Confirmed** is the place whose slot had the name Glowing Dust. Only a description gives it, so the player points at the item once.
- **It stays confirmed** while the slot at that place can be Glowing Dust by its picture, or is covered. Closing the window does not end it.
- **It ends** when that place shows something else or is empty, when the player leaves the quest's maps (80004000 to 80004900), and with another character. A place counts together with the part of the tab in sight.
- **The number** is the sum over the confirmed places.
- **Another place that could be Glowing Dust** is never added. The card asks the player to point at it too.

### What the player sees

The card is there in The Dimlit Path (80004400) alone. A plugin with an empty panel has no card and no chip (`leafpeek/host/screen.py:442`).

| When | The card says |
|---|---|
| Nothing confirmed | `Open the Etc tab and point at your Glowing Dust` |
| The number reads now | `Glowing Dust: 12` |
| Covered, or the window is closed | `Glowing Dust: 12`, in the tone for what is remembered, and `seen 40 s ago` |
| Messages told of more since then | the same, and `at least 3 more picked up since` |
| The place shows something else, or is empty | `Not where it was. Point at your Glowing Dust again` |
| Another place looks the same | also `Another item looks the same. Point at it too` |

- **The messages' number stands apart.** It is not added, since what was dropped or handed over meanwhile is not told. It begins again at each new look.
- **No 0 is shown.** An empty place says only that the item is not there.
- **How many the stage needs** is shown once `tasks/zelya-dust.yaml` has given the number, as `Zelya wants N from the party`. Until then nothing stands there.
- **The web page:** the Overview's card says the same. On other maps it says `Shown in The Dimlit Path, the stage of Forgotten Hollow's party quest that asks for Glowing Dust`.

The plugin is on at first. It names `inventory`, `shop`, `descriptions` and `gain_messages` in `reads`, as the Progression Tracker does.

### The minimap's title

Measure the icon's right edge on the capture first, then find it in a way that holds for this icon too. The rule stays that a title is given only when all of it reads.

### Pictures that are asked for

| Task | For | Can the work begin without it? |
|---|---|---|
| `tasks/dust-stage.yaml`, a recording | whether a message comes; the number rising and falling | Yes. The line about messages is built last, or left out if none comes |
| `tasks/zelya-dust.yaml`, a capture | how many Zelya wants | Yes, without that line |
| `tasks/kerning-party-quest.yaml`, a recording | Kerning City's quest, later | Not needed here |

## Acceptance criteria

Pictures in tests are made by the tests, or are crops of panels with no player's name. "The look-alikes" are Glowing Dust, Glowing Pollen and Fairy Dust.

1. In the Etc tab, a slot in plain view with the look-alikes' picture, known to LeafPeek, and the number 12 gives `name` None, `count` 12, and `could_be` with exactly the three names.
2. The same slot with the hand over the number gives `count` None.
3. For each stored picture that the inventory's tests read today, every field of every slot but `could_be`, and `count` where `could_be` is not empty, is as before.
4. The Progression Tracker's tests pass unchanged, and a session with such a slot in the Etc tab counts nothing for it from the inventory.
5. On map 80004400, before any slot had the name Glowing Dust, the card holds no digit, also with a look-alike of 12 in the tab.
6. After one state in which a slot has the name Glowing Dust, and one in which that slot can be it with 12, the card says 12, and no age.
7. With the window closed for 40 seconds after that, the card says 12, `seen 40 s ago`, in the tone `remembered`.
8. With a second look-alike of 3 at another place, the card still says 12, and asks to point at the other one. After that one had the name Glowing Pollen, it says 12 and asks no more.
9. When the confirmed place is empty, or has another item's name, the card holds no digit and says `Not where it was`.
10. Two messages, of 1 and of 2 Glowing Dust, while the window is closed give `at least 3 more picked up since`, and 12 stays 12. After the next look at the number that line is gone.
11. On each other map of the table the plugin's panel has no parts. Leaving 80004000 to 80004900 and coming back needs a new pointing.
12. The full title of `capture-20261213-174125`, `-174133` or `-174140`, whichever has the minimap fully open, reads as map 80004400 on the Windows PC. A crop of that title is a test in the repository.
13. Over all stored pictures on both computers, no title that is read today reads otherwise.
14. In the recording of `tasks/dust-stage.yaml`, the card's number is the one in the slot at every picture where a person can read it, or it has an age. With no recording yet, this waits for qa.

Run against the code of today: 1 fails (`count` and the names are missing), and 5 to 11 have no plugin to test. 2, 3 and 4 hold today or guard what holds. 12 and 13 need the Windows PC.

## Risks

- **A wrong number is still possible in one case.** The player closes the window, gets rid of all their dust, and Glowing Pollen or Fairy Dust comes to lie at the same place. Then its number stands as dust until the player points at it. Pointing afresh after each closing would prevent it, and would make the card useless.
- **Leaving the stage may go unnoticed** where the next map's name does not read, for example with the minimap at its smallest. The card then stays, with its age growing.
- **The player must point once** in each stay. If that is too much in play, a button "This is Glowing Dust" would do the same, and would work in a browser too.
- **The naming under the mouse was never seen with this item.** It works for other items with shared pictures by the same rule. The recording will show it.
- **The value alone is small:** the player can look at the inventory instead. It pays for the leader, who is handed everybody's dust, and as the ground of part B.
- **The icon's fault may differ from what is expected.** If so, the title gets an item of its own. The plugin works meanwhile with the minimap minimized.
