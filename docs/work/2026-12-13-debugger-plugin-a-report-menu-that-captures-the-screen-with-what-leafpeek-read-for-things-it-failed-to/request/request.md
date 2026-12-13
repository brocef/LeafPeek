# A Report menu in the Debugger plugin

When the player sees LeafPeek fail to recognize something on screen, they should be able to report it in two clicks, without
leaving the game or asking an agent. A report is a capture of the screen, saved with what LeafPeek read from that same picture,
so a developer can see at once what was shown and what was (or wasn't) read.

## What the owner asked for

> Also another capability that would be nice under the debugger plugin would be a way to "report" runtime issues. For example
> "Report unrecognized item" which simply triggers a capture and saves some associated data with it as well (dump of recognized
> items). I'd probably hover my mouse off to the side so that the details panel is also showing.
>
> We could do something similar for unrecognized map names, items in shops, numbers, levels (like 48 right now, not recognized).
> I'm thinking that it would be a multi-level dropdown menu type thing. "Report" -> "Unrecognized Element" -> "Item"/"Map"/"Level"/etc.

## Shape, as asked

- In the Debugger plugin's panel: **Report** → **Unrecognized element** → **Item**, **Map**, **Level**, and so on (for example
  shop rows, numbers such as EXP, HP, MP and mesos, the job, gain lines). The list follows the readers that exist.
- Choosing one takes a capture, after a short countdown like the Capture button's, so the player can move the pointer aside and
  leave an item's description showing.
- Saved with the capture: what was reported (the kind chosen), the time, the font set, the computer the pictures come from, and
  every reading of that picture: each reader's value, or its reason when it has none, and where each area was found. For an item,
  the items recognized on screen (inventory, shop rows, description).

## To settle in the spec

- Where reports go in the data folder, and how they are kept apart from ordinary captures (a category of their own?). Whether
  the newest N are kept, as for captures.
- What the dump holds. It must never hold other players' names, shop titles or chat in a form that might be committed. A report
  stays in the data folder; only crops cut from it may reach the repository (design section 14.5), as for any picture.
- How an agent learns that a report was filed: perhaps a line in `tasks/events.jsonl`, as for collection task results, so the
  Windows or Mac session can process it as it arrives.
- How a multi-level menu fits the plugin kit's panel rows and buttons, which today have no menus; perhaps the panel itself
  steps through the levels, with a Back button.
- Whether it belongs to the Debugger plugin alone, or the core should offer "report" to any plugin.
- A free-text note, if the overlay can take typing without taking the keyboard from the game (it can't today, by design).

## Origin

The owner, on Windows, 2026-12-13, while playing. At that moment the level badge read 48 and LeafPeek read no level: the Windows
set has no level digits of its own yet (the 7 waits for its label check, and the 8 hasn't been looked at).
