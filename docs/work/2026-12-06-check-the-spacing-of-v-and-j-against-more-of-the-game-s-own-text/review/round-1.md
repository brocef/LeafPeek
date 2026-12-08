---
verdict: accepted
judges: 1
---

# Review, round 1

Separate read-only reviewer (tcw:reviewer). Names-font, gains and NPC shop tests 83 passed; the player-shop rows 4 passed
with -123013's last row now expected as "Pet Equip Jump Scroll: Intermediate"; check-rules and tcw validate clean.

1. No misreading: every reader accepts a text only when it has exactly one reading; 5,923 drawn texts with a J next to
   every letter read back as themselves (texts ending in "f" read as nothing, with or without a J: a side effect of
   drawing, not of this change); pairs without a J are unchanged; I/l cases stay unread as before.
2. "Milk Jug" is real: gameplay-2026-12-03 frame 000446 and gains-bright frame 000103 show the player's own pickup line
   "Milk Jug x1 earned. (Etc)".
3. The gap tests and the spacing test fail with the old J (7 failures); the read-back tests do not guard the values,
   which the spec does not ask. No other player's whole name in the tests.

Needs a separate change: drawn test texts ending in "f" read as nothing (`Font.draw` cuts the f's empty column).
