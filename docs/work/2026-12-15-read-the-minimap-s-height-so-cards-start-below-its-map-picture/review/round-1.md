---
verdict: rejected
judges: 1
---

# Review round 1

**Who reviewed:** an independent, read-only reviewer, who drove pictures through the engine, the view and the layout and compared the layout with main's; and the orchestrator, who read the change and looked at the six pieces and the picture. The orchestrator did not reproduce the
findings; finding 1 follows from `_bottom`'s second condition. The full run was stopped, since the code changes again.

## To fix

1. **Moderate: opening the minimap can leave the card on top of it.** The player opens it by clicking "+", and the pointer then covers the button. `state` gives None, `_bottom` gives up although the border and the corner are clear, and the bar's old edge of 20 stands until the pointer
   leaves. With the hand at 81 places on "+", this happened at 19. The reviewer's fix: with no state, try both corners; that gave 226 in all 19. A sure edge needs the whole border and a whole corner, so this is no guess.
2. **Low: a minimap that is moved down and back leaves its lower edge held for 60 seconds.** Whether the game allows it is not known. Drop the held edges when the corner of the minimap's area moves, if that is as small as it looks.
3. **Low, words only:** at text size 250%, a dimmed title bar can lie over the status bar where main's did not (84 of 900 made-up cases with two or three cards at 1280 x 720 and an edge of 226; with five cards this change does better than main). Say so in the spec's section 6.
4. **Words:** `README.md` says "None when it is not certain", but the state keeps the last value accepted.

## No defect found

- A closed or minimized minimap, or a covered WORLD button: the card is back at 142 just after 3 seconds, followed from the reader to the layout.
- With the edge at 130 or less, or missing: 167,145 placements the same as main's, dock, notices, dragged and folded cards included.
- The Debugger, the pages and the report files; cut-off pictures and odd arrays.
- **The pieces** show no name and no chat. The two that were painted grey were painted before their only commit.
