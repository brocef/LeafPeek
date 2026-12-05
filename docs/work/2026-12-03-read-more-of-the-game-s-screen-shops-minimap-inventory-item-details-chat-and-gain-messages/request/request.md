# Read more of the game's screen: shops, minimap, inventory, item details, chat and gain messages

The project owner wants LeafPeek to read these things and make them available to plugins (apps and extensions). This is a list to
plan from, not work to start now. Each one becomes its own part, tackled one at a time.

| What to read | Already planned or done |
|---|---|
| Character name, level, EXP, HP, MP, job ("etc.") | Being built in milestone 1 |
| Shop information | Not planned |
| Minimap: which of its three states it is in (minimized, compact, full) | Not planned |
| Minimap: map name | Milestone 3 |
| Minimap: the player's rough position on the map | Not planned |
| The player's inventory | Only mesos, in milestone 3 |
| The item the mouse is over: its information and stats | Not planned |
| Chat messages in the game | Not scheduled; needs its own design first |
| Item and EXP gain messages | Not planned, except as an open question about EXP lines |
| "and more" | To be added here |

## Known difficulties

- **Item and EXP gain messages** are shown very briefly and are somewhat hard to see (project owner). At the default of about 4
  readings per second, some could be missed.
- **Chat** shows other players' words. Design section 18, question 5 lists what must be decided first: whispers, players turning chat
  reading on explicitly, and what may be passed on to plugins.
- **Shops, inventory and item details** show item names. Reading them may need an item list, and using NiaDB's needs its permission
  (design section 16.1).

## Origin

Listed by the project owner in conversation on 2026-12-03, while milestone 1 part 1 was being built.

## References

- `docs/design.md` sections 6.5 (planned readers), 16.1 (how other projects read shops), 17 (milestones) and 18 (open questions)
- leafpeek.work/2026-12-01-milestone-3-apps-and-the-host: map name, mesos and party size
- `docs/findings-m0-situations.md`: the minimap's name box changes size, and shops have a narrower mesos box

## Added 2026-12-03

The recording `gameplay-2026-12-03` (in the data folder, 3.5 minutes of fighting, 1366 × 768, 4 frames per second) shows EXP, meso and item gain messages, which stack up at
the bottom right and fade, and the minimap in its full and compact states. A party bonus is a separate line: "You received EXP (+9)" and "Bonus EXP for PARTY (+3)" match a rise
of 12 in the status bar.
