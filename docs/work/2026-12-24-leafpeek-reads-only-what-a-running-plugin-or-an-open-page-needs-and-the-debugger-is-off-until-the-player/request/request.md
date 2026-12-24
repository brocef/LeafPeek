# LeafPeek reads only what a running plugin or an open page needs, and the Debugger is off until the player turns it on

Asked for by the owner in chat on 2026-12-24: "if a plugin is off, stop collecting data needed only by that plugin. For example, if no running plugin subscribes to EXP values or changes, we don't need to bother reading it. The debugger reads everything, so we should probably make that off by default as most people don't need it."

It saves work with every picture, on the player's own computer above all where their browser does the reading, and it reads no more of the screen than somebody asked for.

## Part 1, by itself and first: the Debugger is off by default

- A player who has not chosen gets it turned off; whoever has turned it on or off keeps their choice.
- Development mode may keep it on.
- The first page that a new player sees must say well enough without it what is read ("What is read" on the Overview does). The README, the guides and the web app that name it say how to turn it on.

## Part 2: read what is needed

- **A plugin says what it uses.** Today `plugin.yaml` lists its events, but every plugin gets all values, so nobody knows what it needs. A plugin that does not say, as those of other authors today, gets everything as before.
- **From the need to the readers:** events and values rest on readers, and readers on each other. To be found out in the spec, for example: another character is noticed by name, job and level; an EXP gain needs the level; whose shop it is needs the player's name; a shop visit names the map.
- **Others who need values:** the Overview's status bar and "What is read" while a page is open that shows them, a program that uses `Engine`, recordings around a level-up or a death, the learning of item pictures, and the details of a problem report.
- **Turning on in the middle of play works at once,** and nothing is made up for the time before: no gain, no level-up and no death from an old value to a new one.
- **"Not looked for" is not "not in the picture",** and not "does not read" either. The page says which it is.

## Narrowed by the owner, the same day

"Maybe we can always read the status bar since that's easy, but I'm mainly worried about reading things like the inventory, player shops, drop/EXP gain messages, etc."

- **The status bar is always read,** whatever is turned on: name, job, level, EXP, HP and MP. Where this differs from the text above, this holds. So level-ups, deaths, another character, the Overview's status bar and the EXP events keep what they rest on.
- **Read only when somebody needs it:** the inventory, player shops, NPC shops, item descriptions, and the gain messages (EXP, mesos, items).
- **The minimap** was not named. The spec decides by what it costs and by who needs the map's name.
- **A trap to look at:** the inventory's items are named by pictures that LeafPeek learns in shops and descriptions. With the Market Analyzer off and shops no longer read, the Progression Tracker could name fewer items. The spec says what holds then.

## What it can save

Measured on 2026-12-21, for one picture of a shop: 58 ms of reading, of which the player's shop 29, the inventory 9, the item descriptions 11, and every other panel and reader under 2.3. So the EXP by itself saves little; a player with the Progression Tracker alone would save the most, since shops and descriptions are then not needed. The spec measures it anew, also in the browser, since much has become faster since.

## Origin

Chat, after the new design of the Overview's cards.

## References

- `leafpeek.work/2026-12-21-read-each-picture-faster-measure-where-the-time-goes-then-cut-the-costly-parts-for-the-server-first`: the measurements
- `leafpeek.work/2026-12-23-leafpeek-says-what-it-is-reading-now-and-exactly-which-part-of-it-cannot-be-read-and-why-on-the-web-page-and`: "What is read", which has to know what is not looked for
- `leafpeek.work/2026-12-24-the-progression-tracker-pauses-by-itself-while-the-player-is-away-and-goes-on-when-they-are-back`: needs signs of the player, some from panels that no plugin asks for
- `leafpeek/engine/analysis.py`: `Parts` and `unseen` ("not looked for") exist already, for pictures that come in parts

No blockers.
